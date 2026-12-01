// Writes the CC Switch import link that sub2api's "Import to CC Switch" button builds
// for an OpenAI group. Fictional key; the endpoint is the local mock used by run_codex.py.
import { writeFileSync } from 'node:fs'
import { it } from 'vitest'
import { CC_SWITCH_USAGE_SCRIPT, buildCcSwitchImportDeeplink } from '@/utils/ccswitchImport'

it('writes the Codex CC Switch import deeplink', () => {
  const link = buildCcSwitchImportDeeplink({
    baseUrl: 'http://127.0.0.1:18999',
    platform: 'openai',
    clientType: 'claude',
    providerName: 'Sub2API PR1135 Evidence',
    apiKey: 'sk-evidence-imported-fake',
    usageScript: CC_SWITCH_USAGE_SCRIPT
  })
  writeFileSync(process.env.PR1135_LINK_OUT as string, `${link}\n`)
})
