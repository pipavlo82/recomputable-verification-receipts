import { readFileSync } from "node:fs"
import { join } from "node:path"
import { parseJsonBytes, loadJson, makeBundle, GateRejection, canonicalDigest } from "./probe.ts"

const [folder, fixtures] = process.argv.slice(2)
const schema = loadJson(join(folder, "rvr.schema.json"))
const profile = loadJson(join(folder, "verification-profile.json"))
const rows = JSON.parse(readFileSync(fixtures, "utf8")).map((v: { id: string, wire: string }) => {
  const input = parseJsonBytes(Buffer.from(v.wire, "utf8"))
  try {
    const { receipt } = makeBundle(input, profile, canonicalDigest(profile), schema)
    return { id: v.id, status: receipt.outcome, receipt }
  } catch (error) {
    if (!(error instanceof GateRejection) || error.reasonCode !== "rvr.gate.schema_invalid" ||
        !error.message.startsWith("evidence set:")) throw error
    return { id: v.id, status: error.reasonCode }
  }
})
console.log(JSON.stringify(rows))
