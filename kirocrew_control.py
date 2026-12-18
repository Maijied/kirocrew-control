#!/usr/bin/env python3
"""Kiro Crew Control — GTK4/Libadwaita desktop utility for Kiro Crew and Kiro IDE."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

APP_DIR = Path(__file__).resolve().parent
PROJECTS_ROOT = Path(os.environ.get("PROJECTS_ROOT", str(Path.home() / "Projects"))).expanduser()
PDF_GUIDE_PATH = APP_DIR / "Kiro-Crew-Usage-Guide.pdf"
APP_ICON_PATH = APP_DIR / "assets" / "icon.png"
CHROME_MAIZIED = Path.home() / ".local" / "bin" / "chrome-maizied"

FALLBACK_MODELS = [
    "auto",
    "claude-sonnet-4.5",
    "claude-haiku-4.5",
    "deepseek-3.2",
    "minimax-m2.5",
    "minimax-m2.1",
    "glm-5",
    "qwen3-coder-next",
]


def resolve_bin(name: str, fallback: str | None = None) -> str:
    """Resolve an executable from PATH or common user local bin locations."""
    found = shutil.which(name)
    if found:
        return found
    local_candidate = Path.home() / ".local" / "bin" / name
    if local_candidate.exists():
        return str(local_candidate)
    return fallback or name


KIROCREW_BIN = resolve_bin("kirocrew")
KIRO_BIN = resolve_bin("kiro", "/usr/bin/kiro")


def list_project_dirs(root: Path) -> list[Path]:
    """Return sorted visible directories inside the standalone utility's folder."""
    if not root.is_dir():
        return [root]
    dirs = [
        entry
        for entry in sorted(root.iterdir(), key=lambda p: p.name.lower())
        if entry.is_dir() and not entry.name.startswith(".")
    ]
    return [root, *dirs]


def extract_token_url(output: str) -> str | None:
    """Extract the http://localhost URL from `kirocrew token` output."""
    match = re.search(r"https?://\S+", output)
    return match.group(0) if match else None


def parse_models_output(output: str) -> list[str]:
    """Parse model identifiers from `kirocrew models` output."""
    models: list[str] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("* configured"):
            continue
        if line.startswith("*"):
            line = line[1:].strip()
        token = line.split()[0]
        if re.fullmatch(r"[a-z0-9][a-z0-9._-]+", token):
            models.append(token)
    return models or list(FALLBACK_MODELS)


def open_url_preferred(url: str) -> tuple[bool, str]:
    """Open URL using the Maizied Chrome launcher if present, else xdg-open."""
    cmd = [str(CHROME_MAIZIED), url] if CHROME_MAIZIED.exists() else ["xdg-open", url]
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, f"Opened {url}"
    except OSError as exc:
        return False, f"Failed to open browser: {exc}"


def open_in_terminal(command_str: str, cwd: Path) -> tuple[bool, str]:
    """Launch an interactive shell command in the available Linux terminal."""
    terminals: list[list[str]] = []
    if shutil.which("gnome-terminal"):
        terminals.append(["gnome-terminal", f"--working-directory={cwd}", "--", "bash", "-lc", command_str])
    if shutil.which("ptyxis"):
        terminals.append(["ptyxis", "--working-directory", str(cwd), "--", "bash", "-lc", command_str])
    if shutil.which("x-terminal-emulator"):
        terminals.append(["x-terminal-emulator", "-e", "bash", "-lc", f"cd {shlex_quote(str(cwd))} && {command_str}"])

    for cmd in terminals:
        try:
            subprocess.Popen(cmd, cwd=str(cwd), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, f"Launched in {cmd[0]} ({cwd.name})"
        except OSError:
            continue
    return False, "No supported terminal emulator found (gnome-terminal, ptyxis, or x-terminal-emulator)."


def shlex_quote(value: str) -> str:
    """Safely single-quote a string for POSIX shells."""
    return "'" + value.replace("'", "'\"'\"'") + "'"


class KiroCrewControlWindow(Adw.ApplicationWindow):
    """Main window for controlling Kiro Crew, Kiro IDE, and project runs."""

    def __init__(self, app: Adw.Application) -> None:
        super().__init__(application=app, title="Kiro Crew Control")
        self.set_default_size(980, 740)

        self.project_dirs = list_project_dirs(PROJECTS_ROOT)
        self.selected_project = self.project_dirs[0]
        self.models = list(FALLBACK_MODELS)
        self.telemetry_enabled = False
        self.remote_control_enabled = False

        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toast_overlay.set_child(root_box)

        header = Adw.HeaderBar()
        if APP_ICON_PATH.exists():
            title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            logo = Gtk.Image.new_from_file(str(APP_ICON_PATH))
            logo.set_pixel_size(24)
            title_lbl = Gtk.Label(label="Kiro Crew Control")
            title_lbl.add_css_class("heading")
            title_box.append(logo)
            title_box.append(title_lbl)
            header.set_title_widget(title_box)
        root_box.append(header)

        refresh_btn = Gtk.Button.new_from_icon_name("view-refresh-symbolic")
        refresh_btn.set_tooltip_text("Refresh status & models")
        refresh_btn.connect("clicked", lambda *_: self.refresh_all())
        header.pack_start(refresh_btn)

        pdf_btn = Gtk.Button(label="Usage PDF")
        pdf_btn.set_tooltip_text(str(PDF_GUIDE_PATH))
        pdf_btn.connect("clicked", lambda *_: self.open_usage_pdf())
        header.pack_end(pdf_btn)

        scrolled = Gtk.ScrolledWindow(vexpand=True)
        root_box.append(scrolled)

        clamp = Adw.Clamp(maximum_size=940, margin_top=16, margin_bottom=16, margin_start=16, margin_end=16)
        scrolled.set_child(clamp)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        clamp.set_child(content)

        content.append(self._build_status_group())
        content.append(self._build_launch_group())
        content.append(self._build_runner_group())
        content.append(self._build_service_group())
        content.append(self._build_console_group())

        self.refresh_all()

    def _build_status_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(
            title="Workstation Status",
            description="Live state for kirocrew.service (port 5476) and Kiro IDE",
        )
        self.status_row = Adw.ActionRow(title="Service &amp; Gateway", subtitle="Checking…")
        if APP_ICON_PATH.exists():
            row_icon = Gtk.Image.new_from_file(str(APP_ICON_PATH))
            row_icon.set_pixel_size(36)
            self.status_row.add_prefix(row_icon)
        self.service_badge = Gtk.Label(label="…")
        self.service_badge.add_css_class("caption")
        self.status_row.add_suffix(self.service_badge)
        group.add(self.status_row)

        self.flags_row = Adw.ActionRow(title="Runtime &amp; Toggles", subtitle="Checking…")
        group.add(self.flags_row)
        return group

    def _build_launch_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Quick Launch &amp; Workspace")

        project_names = [
            f"{p.name} ({p})" if p != PROJECTS_ROOT else f"Projects Root ({p})"
            for p in self.project_dirs
        ]
        self.project_dropdown = Gtk.DropDown.new_from_strings(project_names)
        self.project_dropdown.set_valign(Gtk.Align.CENTER)
        self.project_dropdown.connect("notify::selected", self._on_project_selected)

        browse_btn = Gtk.Button(label="Browse…")
        browse_btn.set_valign(Gtk.Align.CENTER)
        browse_btn.connect("clicked", self._on_browse_project)

        project_row = Adw.ActionRow(title="Working Directory", subtitle=str(self.selected_project))
        project_row.add_suffix(self.project_dropdown)
        project_row.add_suffix(browse_btn)
        self.project_row = project_row
        group.add(project_row)

        self.model_dropdown = Gtk.DropDown.new_from_strings(self.models)
        self.model_dropdown.set_valign(Gtk.Align.CENTER)
        model_row = Adw.ActionRow(title="Model", subtitle="Used for terminal chat and one-shot prompts")
        model_row.add_suffix(self.model_dropdown)
        group.add(model_row)

        actions_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=8)
        actions_box.set_homogeneous(True)

        buttons = [
            ("Open Dashboard", "suggested-action", self.open_dashboard),
            ("Copy Token URL", None, self.copy_dashboard_token),
            ("Launch Kiro IDE", None, self.launch_kiro_ide),
            ("Terminal Chat", None, lambda: self.launch_terminal_chat(continue_chat=False)),
            ("Continue Chat", None, lambda: self.launch_terminal_chat(continue_chat=True)),
        ]
        for label, css_class, handler in buttons:
            btn = Gtk.Button(label=label)
            if css_class:
                btn.add_css_class(css_class)
            btn.connect("clicked", lambda _b, fn=handler: fn())
            actions_box.append(btn)

        action_row = Adw.PreferencesRow()
        action_row.set_child(actions_box)
        group.add(action_row)
        return group

    def _build_runner_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="One-Shot Prompt &amp; Spec Runner")

        prompt_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=4, margin_bottom=4)
        self.prompt_entry = Gtk.Entry(placeholder_text="Ask kirocrew chat -m '...' in the selected folder")
        self.prompt_entry.set_hexpand(True)
        self.prompt_entry.connect("activate", lambda *_: self.run_oneshot_prompt())

        send_btn = Gtk.Button(label="Run Prompt")
        send_btn.add_css_class("suggested-action")
        send_btn.connect("clicked", lambda *_: self.run_oneshot_prompt())
        prompt_box.append(self.prompt_entry)
        prompt_box.append(send_btn)

        prompt_row = Adw.PreferencesRow()
        prompt_row.set_child(prompt_box)
        group.add(prompt_row)

        spec_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=4, margin_bottom=4)
        self.spec_entry = Gtk.Entry(placeholder_text="Path to TASK.md spec file for `kirocrew run`")
        self.spec_entry.set_hexpand(True)
        pick_spec_btn = Gtk.Button(label="Pick File…")
        pick_spec_btn.connect("clicked", self._on_pick_spec)
        run_spec_btn = Gtk.Button(label="Run Spec")
        run_spec_btn.connect("clicked", lambda *_: self.run_spec_file())
        spec_box.append(self.spec_entry)
        spec_box.append(pick_spec_btn)
        spec_box.append(run_spec_btn)

        spec_row = Adw.PreferencesRow()
        spec_row.set_child(spec_box)
        group.add(spec_row)
        return group

    def _build_service_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Service, Diagnostics &amp; Toggles")

        row1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=6)
        row1.set_homogeneous(True)
        for label, handler in [
            ("Doctor", lambda: self.run_to_console([KIROCREW_BIN, "doctor"], "Running kirocrew doctor")),
            ("Status", lambda: self.run_to_console([KIROCREW_BIN, "status"], "Fetching kirocrew status")),
            ("Gateway Logs", lambda: self.run_to_console(["journalctl", "-u", "kirocrew.service", "-n", "80", "--no-pager"], "Loading service logs")),
            ("Restart Service", lambda: self.manage_service("restart")),
            ("Start Service", lambda: self.manage_service("start")),
            ("Stop Service", lambda: self.manage_service("stop")),
        ]:
            btn = Gtk.Button(label=label)
            btn.connect("clicked", lambda _b, fn=handler: fn())
            row1.append(btn)

        row2 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, margin_top=8, margin_bottom=4)
        row2.set_homogeneous(True)
        self.telemetry_btn = Gtk.Button(label="Enable Telemetry")
        self.telemetry_btn.connect("clicked", lambda *_: self.toggle_telemetry())
        self.remote_btn = Gtk.Button(label="Enable Remote Control")
        self.remote_btn.connect("clicked", lambda *_: self.toggle_remote_control())
        row2.append(self.telemetry_btn)
        row2.append(self.remote_btn)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.append(row1)
        box.append(row2)
        pref_row = Adw.PreferencesRow()
        pref_row.set_child(box)
        group.add(pref_row)
        return group

    def _build_console_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Command Output")
        clear_btn = Gtk.Button(label="Clear")
        clear_btn.connect("clicked", lambda *_: self.console_buffer.set_text(""))
        group.set_header_suffix(clear_btn)

        self.console_buffer = Gtk.TextBuffer()
        text_view = Gtk.TextView(buffer=self.console_buffer, editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        text_view.set_top_margin(8)
        text_view.set_bottom_margin(8)
        text_view.set_left_margin(10)
        text_view.set_right_margin(10)

        console_scroll = Gtk.ScrolledWindow(min_content_height=210, vexpand=True)
        console_scroll.set_child(text_view)
        self.console_view = text_view

        frame = Gtk.Frame()
        frame.set_child(console_scroll)
        row = Adw.PreferencesRow()
        row.set_child(frame)
        group.add(row)
        return group

    def show_toast(self, message: str) -> None:
        self.toast_overlay.add_toast(Adw.Toast(title=message))

    def append_console(self, text: str) -> None:
        end_iter = self.console_buffer.get_end_iter()
        self.console_buffer.insert(end_iter, text + ("\n" if not text.endswith("\n") else ""))
        end_mark = self.console_buffer.create_mark(None, self.console_buffer.get_end_iter(), False)
        self.console_view.scroll_to_mark(end_mark, 0.0, False, 0.0, 0.0)

    def run_async(
        self,
        args: list[str],
        on_done: Callable[[int, str], None],
        cwd: Path | None = None,
        timeout: int = 120,
    ) -> None:
        """Execute a subprocess off the UI thread and pass exit code + output back."""

        def worker() -> None:
            try:
                proc = subprocess.run(
                    args,
                    cwd=str(cwd) if cwd else None,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
                combined = (proc.stdout or "") + (proc.stderr or "")
                GLib.idle_add(on_done, proc.returncode, combined.strip())
            except subprocess.TimeoutExpired:
                GLib.idle_add(on_done, 124, f"Command timed out after {timeout}s: {' '.join(args)}")
            except OSError as exc:
                GLib.idle_add(on_done, 127, f"Failed to execute {' '.join(args)}: {exc}")

        threading.Thread(target=worker, daemon=True).start()

    def run_to_console(self, args: list[str], banner: str, cwd: Path | None = None, timeout: int = 180) -> None:
        self.append_console(f"$ {' '.join(args)}")
        self.show_toast(banner)

        def done(code: int, output: str) -> None:
            if output:
                self.append_console(output)
            self.append_console(f"[exit {code}]\n")
            self.refresh_status()

        self.run_async(args, done, cwd=cwd, timeout=timeout)

    def current_model(self) -> str:
        idx = self.model_dropdown.get_selected()
        if 0 <= idx < len(self.models):
            return self.models[idx]
        return "auto"

    def _on_project_selected(self, dropdown: Gtk.DropDown, _pspec: object) -> None:
        idx = dropdown.get_selected()
        if 0 <= idx < len(self.project_dirs):
            self.selected_project = self.project_dirs[idx]
            self.project_row.set_subtitle(str(self.selected_project))

    def _on_browse_project(self, _btn: Gtk.Button) -> None:
        dialog = Gtk.FileDialog(title="Select Project Directory")
        dialog.set_initial_folder(Gio.File.new_for_path(str(self.selected_project)))
        dialog.select_folder(self, None, self._on_folder_picked)

    def _on_folder_picked(self, dialog: Gtk.FileDialog, result: Gio.AsyncResult) -> None:
        try:
            folder = dialog.select_folder_finish(result)
        except GLib.Error:
            return
        if folder and folder.get_path():
            self.selected_project = Path(folder.get_path())
            self.project_row.set_subtitle(str(self.selected_project))

    def _on_pick_spec(self, _btn: Gtk.Button) -> None:
        dialog = Gtk.FileDialog(title="Select Spec File (e.g. TASK.md)")
        dialog.set_initial_folder(Gio.File.new_for_path(str(self.selected_project)))
        dialog.open(self, None, self._on_spec_picked)

    def _on_spec_picked(self, dialog: Gtk.FileDialog, result: Gio.AsyncResult) -> None:
        try:
            picked = dialog.open_finish(result)
        except GLib.Error:
            return
        if picked and picked.get_path():
            self.spec_entry.set_text(picked.get_path())

    def refresh_all(self) -> None:
        self.refresh_status()
        self.refresh_models()

    def refresh_models(self) -> None:
        def done(code: int, output: str) -> None:
            if code == 0 and output:
                self.models = parse_models_output(output)
                self.model_dropdown.set_model(Gtk.StringList.new(self.models))

        self.run_async([KIROCREW_BIN, "models"], done, timeout=20)

    def refresh_status(self) -> None:
        def worker() -> None:
            svc = subprocess.run(["systemctl", "is-active", "kirocrew.service"], capture_output=True, text=True)
            svc_state = (svc.stdout or svc.stderr).strip() or "unknown"

            st = subprocess.run([KIROCREW_BIN, "status"], capture_output=True, text=True, timeout=15)
            uptime = sessions = mem = "?"
            for line in st.stdout.splitlines():
                if "Uptime:" in line:
                    uptime = line.split("Uptime:", 1)[1].strip()
                elif "Sessions:" in line:
                    sessions = line.split("Sessions:", 1)[1].strip()
                elif "Memory:" in line:
                    mem = line.split("Memory:", 1)[1].strip()

            kiro_ver = subprocess.run([KIRO_BIN, "--version"], capture_output=True, text=True, timeout=10)
            kiro_v = kiro_ver.stdout.splitlines()[0].strip() if kiro_ver.returncode == 0 and kiro_ver.stdout else "not found"

            tel = subprocess.run([KIROCREW_BIN, "telemetry", "status"], capture_output=True, text=True, timeout=10)
            tel_on = "Enabled:     yes" in tel.stdout

            rc = subprocess.run([KIROCREW_BIN, "remote-control", "status"], capture_output=True, text=True, timeout=10)
            rc_on = "Remote Control: off" not in rc.stdout

            GLib.idle_add(self._apply_status, svc_state, uptime, sessions, mem, kiro_v, tel_on, rc_on)

        threading.Thread(target=worker, daemon=True).start()

    def _apply_status(
        self,
        svc_state: str,
        uptime: str,
        sessions: str,
        mem: str,
        kiro_v: str,
        tel_on: bool,
        rc_on: bool,
    ) -> None:
        self.telemetry_enabled = tel_on
        self.remote_control_enabled = rc_on
        self.service_badge.set_label(svc_state.upper())
        self.status_row.set_subtitle(f"Uptime: {uptime} | Sessions: {sessions} | {mem}")
        self.flags_row.set_subtitle(
            f"Kiro IDE: {kiro_v} | Telemetry: {'on' if tel_on else 'off'} | Remote Control: {'on' if rc_on else 'off'}"
        )
        self.telemetry_btn.set_label("Disable Telemetry" if tel_on else "Enable Telemetry")
        self.remote_btn.set_label("Disable Remote Control" if rc_on else "Enable Remote Control")

    def open_dashboard(self) -> None:
        def done(code: int, output: str) -> None:
            url = extract_token_url(output)
            if code != 0 or not url:
                self.append_console(output or "Could not obtain dashboard token URL.")
                self.show_toast("Failed to mint dashboard token")
                return
            ok, msg = open_url_preferred(url)
            self.append_console(msg)
            self.show_toast(msg if ok else "Failed to launch browser")

        self.run_async([KIROCREW_BIN, "token"], done, timeout=15)

    def copy_dashboard_token(self) -> None:
        def done(code: int, output: str) -> None:
            url = extract_token_url(output)
            if code != 0 or not url:
                self.show_toast("Failed to mint dashboard token")
                return
            display = Gdk.Display.get_default()
            if display:
                display.get_clipboard().set(url)
            self.append_console(f"Copied dashboard URL: {url}")
            self.show_toast("Dashboard URL copied to clipboard")

        self.run_async([KIROCREW_BIN, "token"], done, timeout=15)

    def launch_kiro_ide(self) -> None:
        try:
            subprocess.Popen([KIRO_BIN, str(self.selected_project)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            msg = f"Launched Kiro IDE in {self.selected_project}"
            self.append_console(msg)
            self.show_toast(msg)
        except OSError as exc:
            self.append_console(f"Failed to launch Kiro IDE: {exc}")
            self.show_toast("Failed to launch Kiro IDE")

    def launch_terminal_chat(self, continue_chat: bool) -> None:
        model = self.current_model()
        cmd_parts = [shlex_quote(KIROCREW_BIN), "chat", "--model", shlex_quote(model)]
        if continue_chat:
            cmd_parts.extend(["--continue", "--or-new"])
        cmd_str = " ".join(cmd_parts) + "; exec bash"
        ok, msg = open_in_terminal(cmd_str, self.selected_project)
        self.append_console(msg)
        self.show_toast(msg)

    def run_oneshot_prompt(self) -> None:
        prompt = self.prompt_entry.get_text().strip()
        if not prompt:
            self.show_toast("Enter a prompt first")
            return
        model = self.current_model()
        self.run_to_console(
            [KIROCREW_BIN, "chat", "-m", prompt, "--model", model],
            f"Running prompt with {model}…",
            cwd=self.selected_project,
            timeout=300,
        )

    def run_spec_file(self) -> None:
        spec = self.spec_entry.get_text().strip()
        if not spec:
            self.show_toast("Pick a spec file first")
            return
        self.run_to_console(
            [KIROCREW_BIN, "run", spec],
            f"Running spec {Path(spec).name}…",
            cwd=self.selected_project,
            timeout=600,
        )

    def manage_service(self, action: str) -> None:
        if action == "restart":
            self.run_to_console(["pkexec", "systemctl", "restart", "kirocrew.service"], "Restarting kirocrew.service…")
            return
        self.run_to_console(["pkexec", "systemctl", action, "kirocrew.service"], f"Running systemctl {action}…")

    def toggle_telemetry(self) -> None:
        sub = "disable" if self.telemetry_enabled else "enable"
        self.run_to_console([KIROCREW_BIN, "telemetry", sub], f"Setting telemetry {sub}…")

    def toggle_remote_control(self) -> None:
        sub = "off" if self.remote_control_enabled else "on"
        self.run_to_console([KIROCREW_BIN, "remote-control", sub], f"Setting remote-control {sub}…")

    def open_usage_pdf(self) -> None:
        if not PDF_GUIDE_PATH.exists():
            self.show_toast("Usage PDF not found")
            return
        ok, msg = open_url_preferred(PDF_GUIDE_PATH.as_uri())
        self.show_toast("Opened Usage PDF" if ok else msg)


class KiroCrewControlApp(Adw.Application):
    """Libadwaita application wrapper."""

    def __init__(self) -> None:
        super().__init__(application_id="dev.kirocrew.Control", flags=Gio.ApplicationFlags.FLAGS_NONE)

    def do_activate(self) -> None:
        win = self.props.active_window
        if not win:
            win = KiroCrewControlWindow(self)
        win.present()


def main() -> int:
    app = KiroCrewControlApp()
    return app.run(None)


if __name__ == "__main__":
    raise SystemExit(main())
