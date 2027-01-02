import { object, owns, scalarCompare } from './schema_json.ts';
import { anchorName, InvalidURI, UnsupportedURI, parse, schemaAddress, selector } from './uri.ts';

const dialects = new Set(['https://json-schema.org/draft/2020-12/schema', 'urn:rvr:lab:constraints-v1']);
const uriGap = 'SCHEMA_URI_CAPABILITY_UNAVAILABLE';
const maps = ['$defs', 'properties', 'patternProperties', 'dependentSchemas'];
const lists = ['allOf', 'anyOf', 'oneOf', 'prefixItems'];
const singles = ['items', 'not', 'if', 'then', 'else', 'contains', 'additionalProperties', 'propertyNames',
  'unevaluatedItems', 'unevaluatedProperties'];
type Node = {role: string, path: string, base: string, dialect?: string, value: any,
  issues: Set<string>, structural: Node[], conjunctive: Node[], reference?: {token: any}};

function dialectIdentifier(value: unknown): value is string {
  try { return parse(value).scheme !== null; }
  catch (error) { if (!(error instanceof InvalidURI)) throw error; return false; }
}

const ptr = (path: string, token: string) => path + '/' + token.replaceAll('~', '~0').replaceAll('/', '~1');
const nonEmpty = (map: Record<string, any>, key: string) => owns(map, key) ? map[key] : undefined;
const invalid = () => ({invalid: 'GRAPH_BINDING_INVALID', unsupported: null, assertions: [], resources: []});

export function graphAnalysis(documents: [string, any][], spec: Record<string, any>, pins: Record<string, string>) {
  const schemas = new Map(documents);
  const config = owns(spec, 'graph') ? spec.graph : {};
  const keys = ['bases', 'resourceBindings', 'resourceAliases', 'dialectAliases', 'extensions'];
  if (!object(config) || Object.keys(config).some(k => ![...keys, 'entries', 'policy', 'catalogOnly'].includes(k)) ||
      keys.some(k => owns(config, k) && !object(config[k]))) return invalid();
  const policy = nonEmpty(config, 'policy') ?? 'reachable';
  const entries = owns(config, 'entries') ? config.entries : [...schemas.keys()];
  const bases = config.bases ?? {}, bindings = config.resourceBindings ?? {}, aliases = config.resourceAliases ?? {};
  const migrations = config.dialectAliases ?? {};
  if (!['reachable', 'catalog'].includes(policy) || (owns(config, 'policy') && config.policy == null) ||
      !Array.isArray(entries) || (schemas.size > 0 && !entries.length) || new Set(entries).size !== entries.length ||
      entries.some(r => !schemas.has(r)) || [...Object.keys(bases), ...Object.keys(spec.dialects)].some(r => !schemas.has(r)))
    return invalid();
  if (Object.entries(migrations).some(([a,b]) => !dialectIdentifier(a) || dialects.has(a) || typeof b !== 'string' || !dialects.has(b)))
    return invalid();
  const table = new Map<string, Node[]>(), byLocation = new Map<string, Map<string, Node>>(), roots = new Map<string, Node>();
  const anchors = new Map<string,Set<Node>>();
  const issues = new Set<string>(), capabilityGaps = new Set<string>();

  function scan(role: string, value: any, path: string, parentBase: string, inherited?: string): Node {
    const schema = object(value) ? value : {};
    const root = path === '', resource = root || owns(schema, '$id');
    const announced = nonEmpty(schema, '$id');
    const local = new Set<string>();
    let base = parentBase;
    if (owns(schema, '$id')) {
      try { base = schemaAddress(parentBase,announced,true)[0]; }
      catch (error) {
        if (error instanceof UnsupportedURI) local.add(uriGap);
        else if (error instanceof InvalidURI) local.add('RESOURCE_ID_INVALID');
        else throw error;
      }
    }
    const tokens: any[] = [];
    if (root && owns(spec.dialects, role)) tokens.push(spec.dialects[role]);
    if (resource && owns(bindings, base)) tokens.push(bindings[base]);
    if (owns(schema, '$schema')) {
      if (!resource) local.add('SCHEMA_DIALECT_INVALID');
      tokens.push(schema.$schema);
    }
    const choices = tokens.map(t => {
      if (!dialectIdentifier(t)) { local.add('SCHEMA_DIALECT_INVALID'); return undefined; }
      return nonEmpty(migrations, t) ?? t;
    });
    const selected = tokens.length ? choices[0] : inherited;
    if (selected === undefined || new Set(choices).size > 1) local.add('SCHEMA_DIALECT_INVALID');
    const node: Node = {role, path, base, dialect: selected, value, issues: local, structural: [], conjunctive: []};
    byLocation.get(role)!.set(path, node);
    if (resource && !local.has('RESOURCE_ID_INVALID') && !local.has(uriGap)) table.set(base, [...(table.get(base) ?? []), node]);
    if (selected === undefined || !dialects.has(selected) || local.has(uriGap)) return node;
    for (const keyword of ['$anchor','$dynamicAnchor']) {
      if (!owns(schema,keyword)) continue;
      const name = schema[keyword];
      if (typeof name !== 'string' || !anchorName.test(name)) local.add('RESOURCE_ANCHOR_INVALID');
      else if (!local.has('RESOURCE_ID_INVALID')) {
        const key = JSON.stringify([base,name]);
        if (!anchors.has(key)) anchors.set(key,new Set());
        anchors.get(key)!.add(node);
      }
    }
    if (owns(schema, '$ref')) node.reference = {token: schema.$ref};
    if (owns(schema, '$dynamicRef')) local.add('DYNAMIC_REFERENCE_NOT_SUPPORTED');
    const touch = (keyword: string, childPath: string, child: any) => {
      const next = scan(role, child, childPath, base, selected);
      if (keyword !== '$defs') node.structural.push(next);
      if (keyword === 'allOf') node.conjunctive.push(next);
    };
    for (const keyword of maps) {
      if (!owns(schema, keyword)) continue;
      if (!object(schema[keyword])) { local.add('SCHEMA_NODE_INVALID'); continue; }
      for (const [key, child] of Object.entries(schema[keyword])) touch(keyword, ptr(ptr(path, keyword), key), child);
    }
    for (const keyword of lists) {
      if (!owns(schema, keyword)) continue;
      if (!Array.isArray(schema[keyword])) { local.add('SCHEMA_NODE_INVALID'); continue; }
      schema[keyword].forEach((child: any, index: number) => touch(keyword, ptr(ptr(path, keyword), String(index)), child));
    }
    for (const keyword of singles) if (owns(schema, keyword)) touch(keyword, ptr(path, keyword), schema[keyword]);
    return node;
  }

  for (const [role, doc] of documents) {
    byLocation.set(role, new Map());
    let base = '@role:' + role;
    if (owns(bases,role)) {
      const authoredBase = bases[role];
      try {
        base = schemaAddress('',authoredBase,true)[0];
        if (authoredBase.includes('#')) return invalid();
      } catch (error) {
        if (error instanceof UnsupportedURI) { capabilityGaps.add(uriGap); base=authoredBase; }
        else if (error instanceof InvalidURI) return invalid();
        else throw error;
      }
    }
    roots.set(role, scan(role, doc, '', base));
  }
  for (const key of Object.keys(bindings)) if (!table.has(key) || key.startsWith('@role:')) issues.add('GRAPH_BINDING_INVALID');
  for (const [alias, to] of Object.entries(aliases)) {
    if (typeof to !== 'string' || !table.has(to) || table.has(alias) || to.startsWith('@role:'))
      issues.add('GRAPH_BINDING_INVALID');
    try {
      const [key,fragment] = schemaAddress('',alias,true);
      if (key !== alias || fragment !== null) issues.add('GRAPH_BINDING_INVALID');
    } catch (error) {
      if (error instanceof UnsupportedURI) capabilityGaps.add(uriGap);
      else if (error instanceof InvalidURI) issues.add('GRAPH_BINDING_INVALID');
      else throw error;
    }
  }

  const queue: Node[] = entries.map((r: string) => roots.get(r)!);
  if (policy === 'catalog') for (const alternatives of table.values()) queue.push(...alternatives);
  const resolved = new Map<Node, Node>(), resources = new Set<string>(), seen = new Set<Node>();
  for (let i = 0; i < queue.length; i++) {
    const node = queue[i];
    if (seen.has(node)) continue;
    seen.add(node);
    const siblings = table.get(node.base) ?? [];
    const fingerprints = new Set(siblings.map(n => JSON.stringify([pins[n.role], n.path, n.dialect ?? null])));
    if (fingerprints.size > 1) issues.add('RESOURCE_ID_CONFLICT');
    for (const issue of node.issues) (issue === 'DYNAMIC_REFERENCE_NOT_SUPPORTED' || issue === uriGap ? capabilityGaps : issues).add(issue);
    if (node.dialect && !dialects.has(node.dialect)) capabilityGaps.add('UNSUPPORTED_DIALECT');
    resources.add(JSON.stringify([siblings.includes(node) ? node.base : node.base + ' (subschema ' + node.path + ')', node.dialect ?? '']));
    queue.push(...node.structural);
    if (!node.reference) continue;
    let address, part, kind, location;
    try {
      [address,part] = schemaAddress(node.base,node.reference.token);
      [kind,location] = selector(part);
    } catch(error) {
      if (error instanceof UnsupportedURI) capabilityGaps.add(uriGap);
      else if (error instanceof InvalidURI) issues.add('RESOURCE_REFERENCE_INVALID');
      else throw error;
      continue;
    }
    const key = nonEmpty(aliases,address) ?? address;
    const matches = table.get(key) ?? [];
    queue.push(...matches);
    let target;
    if (matches.length && kind === 'anchor') {
      const candidates = [...(anchors.get(JSON.stringify([key,location])) ?? [])];
      if (new Set(candidates.map(n => JSON.stringify([pins[n.role],n.path,n.dialect ?? null]))).size > 1) {
        issues.add('RESOURCE_ID_CONFLICT');
        continue;
      }
      candidates.sort((a,b) => scalarCompare(a.role,b.role));
      target = candidates[0];
    } else if (matches.length) {
      target = byLocation.get(matches[0].role)!.get(matches[0].path + location);
    }
    if (!target) { issues.add('RESOURCE_REFERENCE_UNBOUND'); continue; }
    resolved.set(node, target);
    queue.push(target);
  }
  const active = new Set<Node>(), finished = new Set<Node>();
  function visit(node: Node) {
    if (active.has(node)) { capabilityGaps.add('CYCLIC_ASSERTION_NOT_SUPPORTED'); return; }
    if (finished.has(node)) return;
    active.add(node);
    node.conjunctive.forEach(visit);
    const target = resolved.get(node);
    if (target) visit(target);
    active.delete(node);
    finished.add(node);
  }
  entries.forEach((role: string) => visit(roots.get(role)!));
  const listing = [...resources].map(line => JSON.parse(line) as [string,string]);
  listing.sort((a,b) => scalarCompare(a[0],b[0]) || scalarCompare(a[1],b[1]));
  return {invalid: [...issues].sort()[0] ?? null, unsupported: [...capabilityGaps].sort()[0] ?? null,
    assertions: [...finished].map(n => n.value), resources: listing};
}
