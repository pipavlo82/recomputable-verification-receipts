/** Static discovery for the authenticated, local-reference-only schema vocabulary. */
import { check, Exact, obj, text, type Dict } from "./codec"
export const DIALECT = "https://json-schema.org/draft/2020-12/schema"
export const BOOT = "148afeb484d3866c1caae82e574182c1b748dd461dfaeb1d8095ecf4905690c1"
const patterns = new Set([
  "^[0-9a-f]{64}$",
  "^[A-Za-z0-9][A-Za-z0-9._-]*$",
  "^[^/\\\\:][^\\\\:]*$",
  "^#(?:/.*)?$",
  "^/.*$",
  "^(0|[1-9][0-9]*)$",
])
const known = new Set(
  (
    "$schema $id title description type const enum required properties " +
    "additionalProperties items oneOf $ref $defs minItems minLength pattern"
  ).split(" "),
)
export class Unsupported extends Error {}
function count(n: any): bigint {
  check(n instanceof Exact, "numeric constraint")
  return n.nonnegative()
}
function kind(x: any): string {
  if (x === null) return "null"
  if (x instanceof Exact) return "number"
  return Array.isArray(x) ? "array" : typeof x
}
export class Schema {
  badConstraint = false
  private readonly nodes = new Map<string, Dict>()
  private readonly links = new Map<Dict, Dict>()
  constructor(
    private readonly root: Dict,
    starts: string[],
  ) {
    const frontier: [Dict, Set<Dict>][] = []
    for (const id of starts) {
      const node = this.lookup(id)
      this.nodes.set(id, node)
      frontier.push([node, new Set()])
    }
    const seen = new Set<Dict>()
    let unsupported = false
    while (frontier.length) {
      const [v, trail] = frontier.pop()!
      check(obj(v))
      if (trail.has(v)) {
        unsupported = true
        continue
      }
      if (seen.has(v)) continue
      seen.add(v)
      const next = new Set(trail).add(v)
      if (Object.keys(v).some((k) => !known.has(k)) || (v !== root && ("$id" in v || "$schema" in v)))
        unsupported = true
      if ("$ref" in v) {
        const target = this.lookup(v.$ref)
        this.links.set(v, target)
        frontier.push([target, next])
      }
      if ("properties" in v) {
        check(obj(v.properties))
        for (const child of Object.values(v.properties)) frontier.push([child, next])
      }
      if ("items" in v) frontier.push([v.items, next])
      if ("oneOf" in v) {
        check(Array.isArray(v.oneOf) && v.oneOf.length)
        for (const child of v.oneOf) frontier.push([child, next])
      }
      if ("type" in v) check(["array", "object", "string", "null", "boolean"].includes(v.type))
      if ("additionalProperties" in v) check(typeof v.additionalProperties === "boolean")
      if ("const" in v) check(typeof v.const === "string")
      for (const k of ["enum", "required"])
        if (k in v) {
          const list = v[k]
          check(Array.isArray(list) && (k === "required" || list.length))
          check(list.every((x: unknown) => typeof x === "string") && new Set(list).size === list.length)
        }
      for (const key of ["minItems", "minLength"])
        if (key in v) {
          try {
            count(v[key])
          } catch {
            this.badConstraint = true
          }
        }
      if ("pattern" in v) {
        check(text(v.pattern))
        if (!patterns.has(v.pattern)) unsupported = true
      }
    }
    if (unsupported) throw new Unsupported("schema vocabulary")
  }

  private lookup(pointer: string): Dict {
    if (pointer === "#") return this.root
    check(text(pointer) && /^#\/\$defs\/[A-Za-z][A-Za-z0-9._-]*$/.test(pointer))
    const key = pointer.slice(8)
    check(obj(this.root.$defs) && Object.hasOwn(this.root.$defs, key))
    check(obj(this.root.$defs[key]))
    return this.root.$defs[key]
  }

  accepts(value: unknown, id = "#"): boolean {
    check(!this.badConstraint)
    const node = this.nodes.get(id)
    check(node)
    return this.match(node, value)
  }

  private match(s: Dict, value: any): boolean {
    const ref = this.links.get(s)
    if (ref && !this.match(ref, value)) return false
    if (s.type && kind(value) !== s.type) return false
    if ("const" in s && s.const !== value) return false
    if (s.enum && !s.enum.includes(value)) return false
    if (s.oneOf && s.oneOf.filter((sub: Dict) => this.match(sub, value)).length !== 1) return false
    if (obj(value)) {
      if (s.required?.some((key: string) => !Object.hasOwn(value, key))) return false
      for (const [key, child] of Object.entries(value)) {
        if (s.properties && Object.hasOwn(s.properties, key)) {
          if (!this.match(s.properties[key], child)) return false
        } else if (s.additionalProperties === false) return false
      }
    } else if (Array.isArray(value)) {
      if ("minItems" in s && BigInt(value.length) < count(s.minItems)) return false
      if (s.items && !value.every((v) => this.match(s.items, v))) return false
    } else if (typeof value === "string") {
      if ("minLength" in s && BigInt([...value].length) < count(s.minLength)) return false
      if (s.pattern && new RegExp(s.pattern, "u").exec(value)?.[0] !== value) return false
    }
    return true
  }
}
