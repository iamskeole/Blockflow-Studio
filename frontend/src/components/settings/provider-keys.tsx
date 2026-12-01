import { ExternalLink } from 'lucide-react'

import { PROVIDER_REFERRALS } from '@/lib/provider-referrals'
import type { CloudProvider, CredentialName, KeyProvider } from '@/lib/settings/client'
import { cn } from '@/lib/utils'

/** Display metadata for the BYOK providers, shared by Settings and onboarding.
 * The cloud rows get a sign-up link; the local row points at the box's
 * gateway key file instead (there is nothing to sign up for). */
export type ProviderKeySpec = {
  provider: KeyProvider
  credential: CredentialName
  label: string
  /** Overrides the row's default "you pay the provider" help text. */
  description?: string
}

export { CloudProvider }

export const CLOUD_KEY_SPECS: readonly (ProviderKeySpec & { provider: CloudProvider })[] = [
  { provider: 'kie', credential: 'kie_api_key', label: 'Kie' },
  { provider: 'piapi', credential: 'piapi_api_key', label: 'PiAPI' },
]

export const PROVIDER_KEY_SPECS: readonly ProviderKeySpec[] = [
  ...CLOUD_KEY_SPECS,
  {
    provider: 'local',
    credential: 'local_gateway_key',
    label: 'Local',
    description:
      "The llama-swap gateway key — one key for every local door on the box. Copy it from the " +
      'gateway.key file in the box\'s backends/_configs folder. The key stays on the computer running ' +
      "BlockFlow and isn't shown again after you save it.",
  },
] as const

export function providerLabel(provider: KeyProvider): string {
  return PROVIDER_KEY_SPECS.find((s) => s.provider === provider)?.label ?? provider
}

/** "Get a Kie API key" link to the provider's sign-up page. Renders nothing
 * when `lib/provider-referrals.ts` has no URL for the provider. */
export function ProviderSignUpLink({ provider, className }: { provider: KeyProvider; className?: string }) {
  const href = (PROVIDER_REFERRALS as Partial<Record<KeyProvider, string>>)[provider]
  if (!href) return null
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={cn(
        'inline-flex w-fit items-center gap-1 py-0.5 text-sm text-link underline-offset-4 hover:text-link-hover hover:underline',
        className,
      )}
    >
      Get a {providerLabel(provider)} API key
      <ExternalLink className="size-3" aria-hidden="true" />
      <span className="sr-only">(opens in a new tab)</span>
    </a>
  )
}
