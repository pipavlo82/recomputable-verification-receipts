/** Strict JSON scanner. JSON.parse is used only to decode individual string tokens. */
import { createHash } from "node:crypto"

export type Dict = Record<string, any>
export class Invalid extends Error {}
export function check(ok: unknown, message = "invalid input"): asserts ok {
  if (!ok) throw new Invalid(message)
}
export class Exact {
  constructor(readonly lexeme: string) {}
  // Compare a non-negative integral constraint with a concrete collection size.
  // A huge exponent never causes an allocation proportional to its value.
  nonnegative(): bigint {
    const m = /^(-?)([0-9]+)(?:\.([0-9]+))?(?:[eE]([+-]?[0-9]+))?/.exec(this.lexeme)
    check(m && m[0] === this.lexeme)
    const fraction = m[3] ?? ""
    const digits = (m[2] + fraction).replace(/^0+/, "")
    if (!digits) return 0n
    check(!m[1])
    const shift = BigInt(m[4] ?? "0") - BigInt(fraction.length)
    if (shift < 0n) {
      check(-shift <= BigInt(digits.length))
      const cut = digits.length + Number(shift)
      check(!/[1-9]/.test(digits.slice(cut)))
      return cut > 20 ? 10n ** 20n : BigInt(digits.slice(0, cut) || "0")
    }
    return shift > 20n || digits.length > 20 ? 10n ** 20n : BigInt(digits) * 10n ** shift
  }
}
export function obj(value: unknown, keys?: string): value is Dict {
  if (!value || typeof value !== "object" || Array.isArray(value) || value instanceof Exact) return false
  const proto = Object.getPrototypeOf(value)
  if (proto !== Object.prototype && proto !== null) return false
  if (keys === undefined) return true
  const wanted = keys.split(" ")
  return Object.keys(value).length === wanted.length && wanted.every((k) => Object.hasOwn(value, k))
}
export function text(v: unknown): v is string {
  return typeof v === "string" && v.length > 0
}
export function digest(v: unknown): v is string {
  return text(v) && v.length === 64 && !/[^0-9a-f]/.test(v)
}
export const sha = (raw: Uint8Array) => createHash("sha256").update(raw).digest("hex")
export const b64 = (raw: Uint8Array) => Buffer.from(raw).toString("base64")
export function unb64(value: unknown): Buffer {
  check(typeof value === "string")
  const raw = Buffer.from(value, "base64")
  check(b64(raw) === value, "base64 syntax")
  return raw
}
export const scalars = (a: string, b: string) => Buffer.compare(Buffer.from(a), Buffer.from(b))
function stringToken(s: string): string {
  check(!/[\ud800-\udfff]/u.test(s), "non-scalar string")
  return s
}
export function parse(raw: Uint8Array, numeric = false): any {
  let s: string
  try {
    s = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(raw)
  } catch {
    throw new Invalid("invalid UTF-8")
  }
  check(!s.startsWith("\ufeff"), "BOM")
  let i = 0
  const ws = () => {
    while (i < s.length && /[ \t\n\r]/.test(s[i])) i++
  }
  function readString(): string {
    const start = i
    check(s[i++] === '"')
    while (i < s.length) {
      const c = s[i++]
      if (c === "\\") {
        i++
        continue
      }
      if (c === '"') {
        let decoded
        try {
          decoded = JSON.parse(s.slice(start, i))
        } catch {
          throw new Invalid("JSON string")
        }
        return stringToken(decoded)
      }
    }
    throw new Invalid("unterminated string")
  }
  const numericRE = /-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y
  function read(depth: number): any {
    check(depth <= 96, "JSON nesting limit")
    ws()
    if (s[i] === '"') return readString()
    if (s[i] === "{") {
      i++
      ws()
      const v: Dict = Object.create(null)
      if (s[i] === "}") {
        i++
        return v
      }
      while (true) {
        const key = readString()
        check(!Object.hasOwn(v, key), "duplicate decoded member")
        ws()
        check(s[i++] === ":")
        v[key] = read(depth + 1)
        ws()
        if (s[i] === "}") {
          i++
          return v
        }
        check(s[i++] === ",")
        ws()
      }
    }
    if (s[i] === "[") {
      i++
      ws()
      const a: unknown[] = []
      if (s[i] === "]") {
        i++
        return a
      }
      while (true) {
        a.push(read(depth + 1))
        ws()
        if (s[i] === "]") {
          i++
          return a
        }
        check(s[i++] === ",")
      }
    }
    if (s.startsWith("true", i)) {
      i += 4
      return true
    }
    if (s.startsWith("false", i)) {
      i += 5
      return false
    }
    if (s.startsWith("null", i)) {
      i += 4
      return null
    }
    check(numeric, "number outside identity domain")
    numericRE.lastIndex = i
    const m = numericRE.exec(s)
    check(m)
    i = numericRE.lastIndex
    return new Exact(m[0])
  }
  const out = read(0)
  ws()
  check(i === s.length, "trailing input")
  return out
}
function encode(v: any, depth: number): string {
  check(depth <= 96)
  if (v === null || typeof v === "boolean") return JSON.stringify(v)
  if (typeof v === "string") return JSON.stringify(stringToken(v))
  if (Array.isArray(v)) return "[" + Array.from(v, (x) => encode(x, depth + 1)).join(",") + "]"
  check(obj(v), "not RVR JSON")
  return (
    "{" +
    Object.keys(v)
      .sort(scalars)
      .map((k) => JSON.stringify(stringToken(k)) + ":" + encode(v[k], depth + 1))
      .join(",") +
    "}"
  )
}
export const canon = (v: unknown) => Buffer.from(encode(v, 0), "utf8")
export const identity = (v: unknown) => sha(canon(v))
