import { jsxs as i, Fragment as R, jsx as r } from "react/jsx-runtime";
import { useAppApi as L, useNotify as O } from "@kirocrew/app-sdk";
import { PageHeader as B, Btn as n, ErrorNotice as T, StatCard as p, Card as u, CardTitle as m, SearchInput as $, Skeleton as F, EmptyState as M, Badge as d } from "@kirocrew/app-sdk/ui";
import { Folder as q } from "lucide-react";
import { useState as c, useCallback as G, useEffect as H, useMemo as W } from "react";
function _() {
  const s = L(), l = O(), [E, v] = c(!0), [S, y] = c(null), [t, j] = c(null), [h, D] = c([]), [f, A] = c(""), [a, x] = c(null), [w, b] = c(""), [C, k] = c(!1), g = G(async () => {
    v(!0), y(null);
    try {
      const [e, o] = await Promise.all([
        s.get("/api/apps/kirocrew-control/status"),
        s.get("/api/apps/kirocrew-control/projects")
      ]);
      j(e), D(o.projects || []);
    } catch (e) {
      y(e instanceof Error ? e.message : String(e));
    } finally {
      v(!1);
    }
  }, [s]);
  H(() => {
    g();
  }, [g]);
  const N = W(() => {
    const e = f.trim().toLowerCase();
    return e ? h.filter(
      (o) => o.name.toLowerCase().includes(e) || o.path.toLowerCase().includes(e)
    ) : h;
  }, [h, f]);
  async function P(e) {
    try {
      const o = await s.get(
        `/api/apps/kirocrew-control/project?name=${encodeURIComponent(e)}`
      );
      x(o);
    } catch (o) {
      l(o instanceof Error ? o.message : "Failed to inspect project", { type: "error" });
    }
  }
  async function I(e) {
    try {
      const o = await s.post(
        "/api/apps/kirocrew-control/launch-ide",
        { project: e }
      );
      o.ok ? l(`Launched Kiro IDE in ${e}`, { type: "success" }) : l(o.error || "Could not launch Kiro IDE", { type: "error" });
    } catch (o) {
      l(o instanceof Error ? o.message : "Could not launch Kiro IDE", { type: "error" });
    }
  }
  async function K() {
    k(!0);
    try {
      const e = await s.post(
        "/api/apps/kirocrew-control/doctor",
        {}
      );
      b(e.output || `Exited with ${e.exitCode}`);
    } catch (e) {
      l(e instanceof Error ? e.message : "Failed to run doctor", { type: "error" });
    } finally {
      k(!1);
    }
  }
  return /* @__PURE__ */ i(R, { children: [
    /* @__PURE__ */ r(
      B,
      {
        title: "Kiro Crew Control",
        subtitle: t ? `Workspace Library: ${t.projectsRoot}` : "Workstation & Passport Projects Hub",
        actions: /* @__PURE__ */ i("div", { className: "flex gap-2", children: [
          /* @__PURE__ */ r(n, { onClick: () => void g(), children: "Refresh" }),
          /* @__PURE__ */ r(n, { primary: !0, busy: C, onClick: () => void K(), children: C ? "Running Doctor…" : "Run Doctor" })
        ] })
      }
    ),
    /* @__PURE__ */ i("div", { className: "px-6 pb-8 overflow-y-auto flex-1 min-h-0 space-y-5", children: [
      /* @__PURE__ */ r(T, { message: S }),
      /* @__PURE__ */ i("div", { className: "grid gap-3.5 grid-cols-[repeat(auto-fit,minmax(160px,1fr))]", children: [
        /* @__PURE__ */ r(p, { label: "Service", value: t ? t.serviceState : "…", accent: !!(t != null && t.serviceActive) }),
        /* @__PURE__ */ r(p, { label: "Kiro IDE", value: t ? t.kiroIdeVersion : "…" }),
        /* @__PURE__ */ r(p, { label: "Projects", value: t ? String(t.projectCount) : "…" }),
        /* @__PURE__ */ r(p, { label: "Models", value: t ? String(t.models.length) : "…" })
      ] }),
      /* @__PURE__ */ i(u, { children: [
        /* @__PURE__ */ i("div", { className: "flex flex-wrap items-center justify-between gap-3 mb-4", children: [
          /* @__PURE__ */ r(m, { children: "Projects Library" }),
          /* @__PURE__ */ r(
            $,
            {
              value: f,
              onChange: (e) => A(e.target.value),
              placeholder: "Filter projects…"
            }
          )
        ] }),
        E ? /* @__PURE__ */ r(F, { className: "h-32 w-full" }) : N.length === 0 ? /* @__PURE__ */ r(
          M,
          {
            icon: /* @__PURE__ */ r(q, { size: 28 }),
            title: "No matching projects",
            subtitle: "Check your filter or PROJECTS_ROOT configuration."
          }
        ) : /* @__PURE__ */ r("div", { className: "divide-y divide-border", children: N.map((e) => /* @__PURE__ */ i("div", { className: "py-2.5 flex flex-wrap items-center justify-between gap-3", children: [
          /* @__PURE__ */ i("div", { children: [
            /* @__PURE__ */ r("div", { className: "font-medium text-sm", children: e.name }),
            /* @__PURE__ */ r("div", { className: "text-xs text-muted", children: e.path })
          ] }),
          /* @__PURE__ */ i("div", { className: "flex flex-wrap items-center gap-2", children: [
            e.hasGit && /* @__PURE__ */ r(d, { children: "Git" }),
            e.hasReadme && /* @__PURE__ */ r(d, { children: "README" }),
            e.hasAppManifest && /* @__PURE__ */ r(d, { children: "Kiro App" }),
            e.hasTaskSpec && /* @__PURE__ */ r(d, { children: "TASK.md" }),
            /* @__PURE__ */ r(n, { onClick: () => void P(e.name), children: "Inspect" }),
            /* @__PURE__ */ r(n, { primary: !0, onClick: () => void I(e.path), children: "Open in Kiro" })
          ] })
        ] }, e.path)) })
      ] }),
      a && /* @__PURE__ */ i(u, { children: [
        /* @__PURE__ */ i("div", { className: "flex items-center justify-between gap-2 mb-3", children: [
          /* @__PURE__ */ i(m, { children: [
            a.name,
            " ",
            a.gitBranch ? `(${a.gitBranch})` : ""
          ] }),
          /* @__PURE__ */ r(n, { onClick: () => x(null), children: "Close" })
        ] }),
        /* @__PURE__ */ r("p", { className: "text-xs text-muted mb-3", children: a.path }),
        /* @__PURE__ */ i("div", { className: "text-xs mb-3", children: [
          /* @__PURE__ */ r("strong", { children: "Top entries:" }),
          " ",
          a.entries.join(", ") || "None"
        ] }),
        a.readmePreview && /* @__PURE__ */ r("pre", { className: "text-xs p-3 rounded bg-black/20 overflow-x-auto whitespace-pre-wrap", children: a.readmePreview })
      ] }),
      t && t.models.length > 0 && /* @__PURE__ */ i(u, { children: [
        /* @__PURE__ */ r(m, { children: "Available Models" }),
        /* @__PURE__ */ r("div", { className: "flex flex-wrap gap-2 mt-3", children: t.models.map((e) => /* @__PURE__ */ r(d, { children: e.default ? `${e.id} (default)` : e.id }, e.id)) })
      ] }),
      w && /* @__PURE__ */ i(u, { children: [
        /* @__PURE__ */ i("div", { className: "flex items-center justify-between mb-2", children: [
          /* @__PURE__ */ r(m, { children: "Doctor Output" }),
          /* @__PURE__ */ r(n, { onClick: () => b(""), children: "Clear" })
        ] }),
        /* @__PURE__ */ r("pre", { className: "text-xs p-3 rounded bg-black/20 overflow-x-auto whitespace-pre-wrap", children: w })
      ] })
    ] })
  ] });
}
export {
  _ as default
};
