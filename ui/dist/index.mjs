import { jsxs as o, Fragment as M, jsx as r } from "react/jsx-runtime";
import { useAppApi as T, useNotify as O } from "@kirocrew/app-sdk";
import { PageHeader as q, Btn as n, ErrorNotice as G, StatCard as m, Card as d, CardTitle as p, SearchInput as z, Skeleton as H, EmptyState as Q, Badge as u } from "@kirocrew/app-sdk/ui";
import { Folder as U } from "lucide-react";
import { useState as s, useCallback as V, useEffect as J, useMemo as W } from "react";
function re() {
  const c = T(), l = O(), [D, y] = s(!0), [P, x] = s(null), [t, A] = s(null), [f, R] = s([]), [g, F] = s(""), [i, v] = s(null), [w, b] = s(""), [C, j] = s(!1), [N, k] = s(""), [I, E] = s(!1), h = V(async () => {
    y(!0), x(null);
    try {
      const [e, a] = await Promise.all([
        c.get("/apps/kirocrew-control/api/status"),
        c.get("/apps/kirocrew-control/api/projects")
      ]);
      A(e), R(a.projects || []), k(e.projectsRoot || "");
    } catch (e) {
      x(e instanceof Error ? e.message : String(e));
    } finally {
      y(!1);
    }
  }, [c]);
  J(() => {
    h();
  }, [h]);
  const S = W(() => {
    const e = g.trim().toLowerCase();
    return e ? f.filter(
      (a) => a.name.toLowerCase().includes(e) || a.path.toLowerCase().includes(e)
    ) : f;
  }, [f, g]);
  async function K(e) {
    try {
      const a = await c.get(
        `/apps/kirocrew-control/api/project?name=${encodeURIComponent(e)}`
      );
      v(a);
    } catch (a) {
      l(a instanceof Error ? a.message : "Failed to inspect project", { type: "error" });
    }
  }
  async function L(e) {
    try {
      const a = await c.post(
        "/apps/kirocrew-control/api/launch-ide",
        { project: e }
      );
      a.ok ? l(`Launched Kiro IDE in ${e}`, { type: "success" }) : l(a.error || "Could not launch Kiro IDE", { type: "error" });
    } catch (a) {
      l(a instanceof Error ? a.message : "Could not launch Kiro IDE", { type: "error" });
    }
  }
  async function B() {
    j(!0);
    try {
      const e = await c.post(
        "/apps/kirocrew-control/api/doctor",
        {}
      );
      b(e.output || `Exited with ${e.exitCode}`);
    } catch (e) {
      l(e instanceof Error ? e.message : "Failed to run doctor", { type: "error" });
    } finally {
      j(!1);
    }
  }
  async function $() {
    E(!0);
    try {
      await c.post("/apps/kirocrew-control/api/settings", { projectsRoot: N }), l("Projects folder saved", { type: "success" }), v(null), await h();
    } catch (e) {
      l(e instanceof Error ? e.message : "Could not save projects folder", { type: "error" });
    } finally {
      E(!1);
    }
  }
  return /* @__PURE__ */ o(M, { children: [
    /* @__PURE__ */ r(
      q,
      {
        title: "Kiro Crew Control",
        subtitle: t != null && t.projectsRoot ? `Projects folder: ${t.projectsRoot}` : "Choose a projects folder to begin",
        actions: /* @__PURE__ */ o("div", { className: "flex gap-2", children: [
          /* @__PURE__ */ r(n, { onClick: () => void h(), children: "Refresh" }),
          /* @__PURE__ */ r(n, { primary: !0, busy: C, onClick: () => void B(), children: C ? "Running Doctor…" : "Run Doctor" })
        ] })
      }
    ),
    /* @__PURE__ */ o("div", { className: "px-6 pb-8 overflow-y-auto flex-1 min-h-0 space-y-5", children: [
      /* @__PURE__ */ r(G, { message: P }),
      /* @__PURE__ */ o("div", { className: "grid gap-3.5 grid-cols-[repeat(auto-fit,minmax(160px,1fr))]", children: [
        /* @__PURE__ */ r(m, { label: "Linux system service", value: t ? t.serviceState : "…", accent: !!(t != null && t.serviceActive) }),
        /* @__PURE__ */ r(m, { label: "Kiro IDE", value: t ? t.kiroIdeVersion : "…" }),
        /* @__PURE__ */ r(m, { label: "Projects", value: t ? String(t.projectCount) : "…" }),
        /* @__PURE__ */ r(m, { label: "Models", value: t ? String(t.models.length) : "…" })
      ] }),
      /* @__PURE__ */ o(d, { children: [
        /* @__PURE__ */ r(p, { children: "Projects folder" }),
        /* @__PURE__ */ r("p", { className: "text-xs text-muted my-2", children: "Choose an existing folder containing your project directories. The page and agent tools use the same folder." }),
        /* @__PURE__ */ o("div", { className: "flex flex-wrap items-center gap-2", children: [
          /* @__PURE__ */ r(
            "input",
            {
              "aria-label": "Projects folder path",
              className: "min-w-[240px] flex-1 rounded border border-border bg-transparent px-3 py-2 text-sm",
              value: N,
              onChange: (e) => k(e.target.value),
              placeholder: "/home/you/projects"
            }
          ),
          /* @__PURE__ */ r(n, { primary: !0, busy: I, onClick: () => void $(), children: "Save folder" })
        ] })
      ] }),
      /* @__PURE__ */ o(d, { children: [
        /* @__PURE__ */ o("div", { className: "flex flex-wrap items-center justify-between gap-3 mb-4", children: [
          /* @__PURE__ */ r(p, { children: "Projects Library" }),
          /* @__PURE__ */ r(
            z,
            {
              value: g,
              onChange: (e) => F(e.target.value),
              placeholder: "Filter projects…"
            }
          )
        ] }),
        D ? /* @__PURE__ */ r(H, { className: "h-32 w-full" }) : S.length === 0 ? /* @__PURE__ */ r(
          Q,
          {
            icon: /* @__PURE__ */ r(U, { size: 28 }),
            title: "No matching projects",
            subtitle: t != null && t.configured ? "Check your filter or add projects to this folder." : "Choose a projects folder above."
          }
        ) : /* @__PURE__ */ r("div", { className: "divide-y divide-border", children: S.map((e) => /* @__PURE__ */ o("div", { className: "py-2.5 flex flex-wrap items-center justify-between gap-3", children: [
          /* @__PURE__ */ o("div", { children: [
            /* @__PURE__ */ r("div", { className: "font-medium text-sm", children: e.name }),
            /* @__PURE__ */ r("div", { className: "text-xs text-muted", children: e.path })
          ] }),
          /* @__PURE__ */ o("div", { className: "flex flex-wrap items-center gap-2", children: [
            e.hasGit && /* @__PURE__ */ r(u, { children: "Git" }),
            e.hasReadme && /* @__PURE__ */ r(u, { children: "README" }),
            e.hasAppManifest && /* @__PURE__ */ r(u, { children: "Kiro App" }),
            e.hasTaskSpec && /* @__PURE__ */ r(u, { children: "TASK.md" }),
            /* @__PURE__ */ r(n, { onClick: () => void K(e.name), children: "Inspect" }),
            /* @__PURE__ */ r(n, { primary: !0, onClick: () => void L(e.path), children: "Open in Kiro" })
          ] })
        ] }, e.path)) })
      ] }),
      i && /* @__PURE__ */ o(d, { children: [
        /* @__PURE__ */ o("div", { className: "flex items-center justify-between gap-2 mb-3", children: [
          /* @__PURE__ */ o(p, { children: [
            i.name,
            " ",
            i.gitBranch ? `(${i.gitBranch})` : ""
          ] }),
          /* @__PURE__ */ r(n, { onClick: () => v(null), children: "Close" })
        ] }),
        /* @__PURE__ */ r("p", { className: "text-xs text-muted mb-3", children: i.path }),
        /* @__PURE__ */ o("div", { className: "text-xs mb-3", children: [
          /* @__PURE__ */ r("strong", { children: "Top entries:" }),
          " ",
          i.entries.join(", ") || "None"
        ] }),
        i.readmePreview && /* @__PURE__ */ r("pre", { className: "text-xs p-3 rounded bg-black/20 overflow-x-auto whitespace-pre-wrap", children: i.readmePreview })
      ] }),
      t && t.models.length > 0 && /* @__PURE__ */ o(d, { children: [
        /* @__PURE__ */ r(p, { children: "Available Models" }),
        /* @__PURE__ */ r("div", { className: "flex flex-wrap gap-2 mt-3", children: t.models.map((e) => /* @__PURE__ */ r(u, { children: e.default ? `${e.id} (default)` : e.id }, e.id)) })
      ] }),
      w && /* @__PURE__ */ o(d, { children: [
        /* @__PURE__ */ o("div", { className: "flex items-center justify-between mb-2", children: [
          /* @__PURE__ */ r(p, { children: "Doctor Output" }),
          /* @__PURE__ */ r(n, { onClick: () => b(""), children: "Clear" })
        ] }),
        /* @__PURE__ */ r("pre", { className: "text-xs p-3 rounded bg-black/20 overflow-x-auto whitespace-pre-wrap", children: w })
      ] })
    ] })
  ] });
}
export {
  re as default
};
