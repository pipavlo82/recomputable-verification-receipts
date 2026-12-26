/** Private test seam. No production CLI dispatches to this module. */
import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { InvocationFailure, Runner } from "../adapter"
import { compare } from "../comparison"
import { b64, canon, Invalid, parse, unb64, type Dict } from "../codec"
import { Package, TRUSTED } from "../profilespec"

class Instrumented extends Package {
  readonly reads: string[] = []
  constructor(private opts: Dict) {
    super(fileURLToPath(new URL("../package", import.meta.url)))
  }
  bootstrap() {
    if (this.opts.bootstrap === "absent") return undefined
    if (this.opts.bootstrap === "bad") return Buffer.from("wrong")
    return super.bootstrap()
  }
  read(path: string) {
    this.reads.push(path)
    if (!Object.hasOwn(this.opts.files, path)) return super.read(path)
    const value = this.opts.files[path]
    return value === null ? undefined : unb64(value)
  }
}
class Probe extends Runner {
  calls = 0
  constructor(private mode: string | undefined) {
    super()
  }
  evaluate(claim: Dict, payloads: Map<string, Buffer>): Dict {
    this.calls++
    if (this.mode === "exception") throw new InvocationFailure()
    if (this.mode === "invalid") return {}
    const result = super.evaluate(claim, payloads)
    if (this.mode === "inconsistent") result.outcome = "REFUTED"
    return result
  }
}
function run(test: Dict): Dict {
  if ("compare" in test) {
    const [a, b, ca, cb] = test.compare.map(unb64)
    return { decision: compare(a, b, ca, cb) }
  }
  if ("codec" in test) {
    try {
      return { bytes: b64(canon(parse(unb64(test.codec)))) }
    } catch (err) {
      if (err instanceof Invalid) return { invalid: true }
      throw err
    }
  }
  const pkg = new Instrumented(test)
  const engine = new Probe(test.failure)
  const report = engine.verify(parse(unb64(test.request), true), pkg, test.localProfile ?? TRUSTED)
  return { bytes: b64(canon(report)), called: String(engine.calls), read: pkg.reads }
}
process.stdout.write(canon(parse(readFileSync(0)).map(run)))
