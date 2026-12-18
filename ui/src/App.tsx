import { useAppApi, useNotify } from '@kirocrew/app-sdk'
import {
  Badge,
  Btn,
  Card,
  CardTitle,
  EmptyState,
  ErrorNotice,
  PageHeader,
  SearchInput,
  Skeleton,
  StatCard,
} from '@kirocrew/app-sdk/ui'
import { Folder } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'

interface ModelEntry {
  id: string
  default: boolean
  detail: string
}

interface StatusPayload {
  projectsRoot: string | null
  configured: boolean
  projectCount: number
  serviceState: string
  serviceActive: boolean
  kirocrewVersion: string
  kiroIdeVersion: string
  telemetryEnabled: boolean
  remoteControlEnabled: boolean | null
  models: ModelEntry[]
}

interface ProjectItem {
  name: string
  path: string
  hasGit: boolean
  hasReadme: boolean
  hasAppManifest: boolean
  hasTaskSpec: boolean
  modifiedTs: number
}

interface ProjectSummary {
  name: string
  path: string
  gitBranch: string
  entries: string[]
  readmePreview: string
  error?: string
}

export default function KiroCrewControlApp() {
  const api = useAppApi()
  const notify = useNotify()

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<StatusPayload | null>(null)
  const [projects, setProjects] = useState<ProjectItem[]>([])
  const [query, setQuery] = useState('')
  const [selected, setSelected] = useState<ProjectSummary | null>(null)
  const [doctorOut, setDoctorOut] = useState<string>('')
  const [busyDoctor, setBusyDoctor] = useState(false)
  const [folder, setFolder] = useState('')
  const [savingFolder, setSavingFolder] = useState(false)

  const loadAll = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [st, pr] = await Promise.all([
        api.get<StatusPayload>('/apps/kirocrew-control/api/status'),
        api.get<{ projects: ProjectItem[] }>('/apps/kirocrew-control/api/projects'),
      ])
      setStatus(st)
      setProjects(pr.projects || [])
      setFolder(st.projectsRoot || '')
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setLoading(false)
    }
  }, [api])

  useEffect(() => {
    void loadAll()
  }, [loadAll])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return projects
    return projects.filter(
      (p) => p.name.toLowerCase().includes(q) || p.path.toLowerCase().includes(q),
    )
  }, [projects, query])

  async function inspectProject(name: string) {
    try {
      const summary = await api.get<ProjectSummary>(
        `/apps/kirocrew-control/api/project?name=${encodeURIComponent(name)}`,
      )
      setSelected(summary)
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Failed to inspect project', { type: 'error' })
    }
  }

  async function launchIde(projectPath: string) {
    try {
      const res = await api.post<{ ok: boolean; launched?: string; error?: string }>(
        '/apps/kirocrew-control/api/launch-ide',
        { project: projectPath },
      )
      if (res.ok) {
        notify(`Launched Kiro IDE in ${projectPath}`, { type: 'success' })
      } else {
        notify(res.error || 'Could not launch Kiro IDE', { type: 'error' })
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Could not launch Kiro IDE', { type: 'error' })
    }
  }

  async function runDoctor() {
    setBusyDoctor(true)
    try {
      const res = await api.post<{ exitCode: number; output: string }>(
        '/apps/kirocrew-control/api/doctor',
        {},
      )
      setDoctorOut(res.output || `Exited with ${res.exitCode}`)
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Failed to run doctor', { type: 'error' })
    } finally {
      setBusyDoctor(false)
    }
  }

  async function saveFolder() {
    setSavingFolder(true)
    try {
      await api.post('/apps/kirocrew-control/api/settings', { projectsRoot: folder })
      notify('Projects folder saved', { type: 'success' })
      setSelected(null)
      await loadAll()
    } catch (err) {
      notify(err instanceof Error ? err.message : 'Could not save projects folder', { type: 'error' })
    } finally {
      setSavingFolder(false)
    }
  }

  return (
    <>
      <PageHeader
        title="Kiro Crew Control"
        subtitle={status?.projectsRoot ? `Projects folder: ${status.projectsRoot}` : 'Choose a projects folder to begin'}
        actions={
          <div className="flex gap-2">
            <Btn onClick={() => void loadAll()}>Refresh</Btn>
            <Btn primary busy={busyDoctor} onClick={() => void runDoctor()}>
              {busyDoctor ? 'Running Doctor…' : 'Run Doctor'}
            </Btn>
          </div>
        }
      />

      <div className="px-6 pb-8 overflow-y-auto flex-1 min-h-0 space-y-5">
        <ErrorNotice message={error} />

        <div className="grid gap-3.5 grid-cols-[repeat(auto-fit,minmax(160px,1fr))]">
          <StatCard label="Linux system service" value={status ? status.serviceState : '…'} accent={Boolean(status?.serviceActive)} />
          <StatCard label="Kiro IDE" value={status ? status.kiroIdeVersion : '…'} />
          <StatCard label="Projects" value={status ? String(status.projectCount) : '…'} />
          <StatCard label="Models" value={status ? String(status.models.length) : '…'} />
        </div>

        <Card>
          <CardTitle>Projects folder</CardTitle>
          <p className="text-xs text-muted my-2">Choose an existing folder containing your project directories. The page and agent tools use the same folder.</p>
          <div className="flex flex-wrap items-center gap-2">
            <input
              aria-label="Projects folder path"
              className="min-w-[240px] flex-1 rounded border border-border bg-transparent px-3 py-2 text-sm"
              value={folder}
              onChange={(e) => setFolder(e.target.value)}
              placeholder="/home/you/projects"
            />
            <Btn primary busy={savingFolder} onClick={() => void saveFolder()}>Save folder</Btn>
          </div>
        </Card>

        <Card>
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <CardTitle>Projects Library</CardTitle>
            <SearchInput
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter projects…"
            />
          </div>

          {loading ? (
            <Skeleton className="h-32 w-full" />
          ) : filtered.length === 0 ? (
            <EmptyState
              icon={<Folder size={28} />}
              title="No matching projects"
              subtitle={status?.configured ? 'Check your filter or add projects to this folder.' : 'Choose a projects folder above.'}
            />
          ) : (
            <div className="divide-y divide-border">
              {filtered.map((proj) => (
                <div key={proj.path} className="py-2.5 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-medium text-sm">{proj.name}</div>
                    <div className="text-xs text-muted">{proj.path}</div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {proj.hasGit && <Badge>Git</Badge>}
                    {proj.hasReadme && <Badge>README</Badge>}
                    {proj.hasAppManifest && <Badge>Kiro App</Badge>}
                    {proj.hasTaskSpec && <Badge>TASK.md</Badge>}
                    <Btn onClick={() => void inspectProject(proj.name)}>Inspect</Btn>
                    <Btn primary onClick={() => void launchIde(proj.path)}>Open in Kiro</Btn>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        {selected && (
          <Card>
            <div className="flex items-center justify-between gap-2 mb-3">
              <CardTitle>{selected.name} {selected.gitBranch ? `(${selected.gitBranch})` : ''}</CardTitle>
              <Btn onClick={() => setSelected(null)}>Close</Btn>
            </div>
            <p className="text-xs text-muted mb-3">{selected.path}</p>
            <div className="text-xs mb-3">
              <strong>Top entries:</strong> {selected.entries.join(', ') || 'None'}
            </div>
            {selected.readmePreview && (
              <pre className="text-xs p-3 rounded bg-black/20 overflow-x-auto whitespace-pre-wrap">
                {selected.readmePreview}
              </pre>
            )}
          </Card>
        )}

        {status && status.models.length > 0 && (
          <Card>
            <CardTitle>Available Models</CardTitle>
            <div className="flex flex-wrap gap-2 mt-3">
              {status.models.map((m) => (
                <Badge key={m.id}>{m.default ? `${m.id} (default)` : m.id}</Badge>
              ))}
            </div>
          </Card>
        )}

        {doctorOut && (
          <Card>
            <div className="flex items-center justify-between mb-2">
              <CardTitle>Doctor Output</CardTitle>
              <Btn onClick={() => setDoctorOut('')}>Clear</Btn>
            </div>
            <pre className="text-xs p-3 rounded bg-black/20 overflow-x-auto whitespace-pre-wrap">{doctorOut}</pre>
          </Card>
        )}
      </div>
    </>
  )
}
