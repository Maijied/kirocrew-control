declare module '@kirocrew/app-sdk' {
  export interface AppApi {
    get<T = unknown>(path: string): Promise<T>
    post<T = unknown>(path: string, body?: unknown): Promise<T>
  }

  export function useAppApi(): AppApi
  export function useNotify(): (
    message: string,
    opts?: { type?: 'info' | 'success' | 'error' },
  ) => void
}

declare module '@kirocrew/app-sdk/ui' {
  import type {
    ButtonHTMLAttributes,
    ComponentType,
    CSSProperties,
    ForwardRefExoticComponent,
    HTMLAttributes,
    InputHTMLAttributes,
    ReactNode,
    RefAttributes,
  } from 'react'

  export const Btn: ForwardRefExoticComponent<
    ButtonHTMLAttributes<HTMLButtonElement> & {
      primary?: boolean
      danger?: boolean
      busy?: boolean
    } & RefAttributes<HTMLButtonElement>
  >
  export const SearchInput: ComponentType<InputHTMLAttributes<HTMLInputElement>>
  export const Badge: ComponentType<{ variant?: string; children?: ReactNode; className?: string }>
  export const Card: ComponentType<HTMLAttributes<HTMLDivElement> & { children?: ReactNode }>
  export const CardTitle: ComponentType<{ children?: ReactNode; className?: string }>
  export const StatCard: ComponentType<{ label: string; value: string; accent?: boolean }>
  export const Skeleton: ComponentType<{ className?: string; style?: CSSProperties }>
  export const EmptyState: ComponentType<{
    icon: ReactNode
    title: string
    subtitle?: string
    action?: ReactNode
  }>
  export function PageHeader(props: {
    title: ReactNode
    subtitle?: string
    actions?: ReactNode
  }): ReactNode
  export function ErrorNotice(props: { message?: string | null }): ReactNode
}
