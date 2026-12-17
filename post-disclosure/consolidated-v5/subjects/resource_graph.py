"""Bounded authenticated static schema graph for the OPEN-1 experiment."""
from dataclasses import dataclass, field

from uri_py import ANCHOR, InvalidURI, UnsupportedURI, parse, schema_address, selector
from wire_py import KNOWN

SUPPORTED = {KNOWN, 'urn:rvr:lab:constraints-v1'}
URI_GAP = 'SCHEMA_URI_CAPABILITY_UNAVAILABLE'
MAPS = ('$defs', 'properties', 'patternProperties', 'dependentSchemas')
LISTS = ('allOf', 'anyOf', 'oneOf', 'prefixItems')
SINGLES = ('items', 'not', 'if', 'then', 'else', 'contains', 'additionalProperties',
           'propertyNames', 'unevaluatedItems', 'unevaluatedProperties')


def dialect_identifier(value):
    try:
        return parse(value).scheme is not None
    except InvalidURI:
        return False


def pointer(parent, key):
    return parent + '/' + key.replace('~', '~0').replace('/', '~1')


@dataclass(eq=False)
class Node:
    role: str
    path: str
    base: str
    dialect: str | None
    value: object
    problems: set = field(default_factory=set)
    children: list = field(default_factory=list)
    assertions: list = field(default_factory=list)
    ref: object = None


def analyze(schemas, spec, pins):
    problems, limited = set(), set()
    graph = spec.get('graph', {})
    slots = ('bases', 'resourceBindings', 'resourceAliases', 'dialectAliases', 'extensions')
    if (not isinstance(graph, dict) or set(graph) - {*slots, 'policy', 'entries', 'catalogOnly'}
            or any(not isinstance(graph.get(k, {}), dict) for k in slots)):
        return 'GRAPH_BINDING_INVALID', None, [], []
    policy = graph.get('policy', 'reachable')
    entries = graph.get('entries', list(schemas))
    bases, bindings, aliases, dialect_aliases, _ = (graph.get(k, {}) for k in slots)
    if (policy not in ('reachable', 'catalog') or not isinstance(entries, list) or (schemas and not entries)
            or any(not isinstance(r, str) or r not in schemas for r in entries)
            or len(set(entries)) != len(entries) or set(bases) - schemas.keys()
            or set(spec['dialects']) - schemas.keys()):
        return 'GRAPH_BINDING_INVALID', None, [], []
    if any(not dialect_identifier(a) or not isinstance(b, str) or b not in SUPPORTED or a in SUPPORTED
           for a, b in dialect_aliases.items()):
        return 'GRAPH_BINDING_INVALID', None, [], []
    registry, locations, roots, anchors = {}, {}, {}, {}

    def choose(token, errors):
        if not dialect_identifier(token):
            errors.add('SCHEMA_DIALECT_INVALID')
            return None
        return dialect_aliases.get(token, token)

    def discover(role, item, path, parent_base, inherited, root=False):
        obj = item if isinstance(item, dict) else {}
        errors = set()
        boundary = root or '$id' in obj
        base = parent_base
        if '$id' in obj:
            try:
                base = schema_address(parent_base, obj['$id'], declaration=True)[0]
            except InvalidURI:
                errors.add('RESOURCE_ID_INVALID')
            except UnsupportedURI:
                errors.add(URI_GAP)
        commitments = []
        if root and role in spec['dialects']:
            commitments.append(spec['dialects'][role])
        if boundary and base in bindings:
            commitments.append(bindings[base])
        if '$schema' in obj:
            if not boundary:
                errors.add('SCHEMA_DIALECT_INVALID')
            commitments.append(obj['$schema'])
        selected = [choose(x, errors) for x in commitments]
        if len(set(selected)) > 1:
            errors.add('SCHEMA_DIALECT_INVALID')
        dialect = selected[0] if selected else inherited
        if dialect is None:
            errors.add('SCHEMA_DIALECT_INVALID')
        node = Node(role, path, base, dialect, item, errors)
        locations[(role, path)] = node
        if boundary and not errors.intersection({'RESOURCE_ID_INVALID', URI_GAP}):
            registry.setdefault(base, []).append(node)
        if dialect not in SUPPORTED or URI_GAP in errors:
            return node
        if not isinstance(item, (dict, bool)):
            return node
        for keyword in ('$anchor', '$dynamicAnchor'):
            if keyword in obj:
                name = obj[keyword]
                if not isinstance(name, str) or not ANCHOR.fullmatch(name):
                    errors.add('RESOURCE_ANCHOR_INVALID')
                elif not errors.intersection({'RESOURCE_ID_INVALID', URI_GAP}):
                    anchors.setdefault((base, name), set()).add(node)
        node.ref = ('$ref', obj['$ref']) if '$ref' in obj else None
        if '$dynamicRef' in obj:
            errors.add('DYNAMIC_REFERENCE_NOT_SUPPORTED')

        def attach(key, path, child):
            discovered = discover(role, child, path, base, dialect)
            if key != '$defs':
                node.children.append(discovered)
            if key == 'allOf':
                node.assertions.append(discovered)

        for name in MAPS:
            if name in obj and not isinstance(obj[name], dict):
                errors.add('SCHEMA_NODE_INVALID')
            for key, child in obj[name].items() if isinstance(obj.get(name), dict) else ():
                attach(name, pointer(pointer(path, name), key), child)
        for name in LISTS:
            if name in obj and not isinstance(obj[name], list):
                errors.add('SCHEMA_NODE_INVALID')
            for index, child in enumerate(obj[name]) if isinstance(obj.get(name), list) else ():
                attach(name, pointer(pointer(path, name), str(index)), child)
        for name in SINGLES:
            if name in obj:
                attach(name, pointer(path, name), obj[name])
        return node

    for role, document in schemas.items():
        base = '@role:' + role
        if role in bases:
            try:
                value = bases[role]
                base = schema_address('',value,declaration=True)[0]
                if '#' in value:
                    raise InvalidURI('fragment on committed base')
            except InvalidURI:
                return 'GRAPH_BINDING_INVALID', None, [], []
            except UnsupportedURI:
                limited.add(URI_GAP)
                base = value
        roots[role] = discover(role, document, '', base, None, True)
    for binding in bindings:
        if binding not in registry or binding.startswith('@role:'):
            problems.add('GRAPH_BINDING_INVALID')
    for key, target in aliases.items():
        if not isinstance(target, str) or target not in registry or key in registry or target.startswith('@role:'):
            problems.add('GRAPH_BINDING_INVALID')
        try:
            if schema_address('',key,declaration=True) != (key,None):
                problems.add('GRAPH_BINDING_INVALID')
        except InvalidURI:
            problems.add('GRAPH_BINDING_INVALID')
        except UnsupportedURI:
            limited.add(URI_GAP)

    active, assertions, ref_targets = set(), set(), {}
    pending = [roots[r] for r in entries]
    if policy == 'catalog':
        pending.extend(n for group in registry.values() for n in group)
    evidence = set()
    while pending:
        node = pending.pop()
        if node in active:
            continue
        active.add(node)
        equivalent = registry.get(node.base, [])
        if len({(pins[n.role], n.path, n.dialect) for n in equivalent}) > 1:
            problems.add('RESOURCE_ID_CONFLICT')
        gaps = {'DYNAMIC_REFERENCE_NOT_SUPPORTED', URI_GAP}
        problems.update(node.problems - gaps)
        limited.update(node.problems & gaps)
        if node.dialect is not None and node.dialect not in SUPPORTED:
            limited.add('UNSUPPORTED_DIALECT')
        identity = node.base if node in equivalent else node.base + ' (subschema ' + node.path + ')'
        evidence.add((identity, node.dialect or ''))
        pending.extend(node.children)
        if node.ref is not None:
            try:
                address, fragment = schema_address(node.base,node.ref[1])
                kind, location = selector(fragment)
            except InvalidURI:
                problems.add('RESOURCE_REFERENCE_INVALID')
                continue
            except UnsupportedURI:
                limited.add(URI_GAP)
                continue
            key = aliases.get(address, address)
            targets = registry.get(key, [])
            if not targets:
                problems.add('RESOURCE_REFERENCE_UNBOUND')
                continue
            pending.extend(targets)
            if kind == 'anchor':
                candidates = anchors.get((key,location),())
                if len({(pins[n.role],n.path,n.dialect) for n in candidates}) > 1:
                    problems.add('RESOURCE_ID_CONFLICT')
                    continue
                target = min(candidates,key=lambda n:n.role,default=None)
            else:
                target = locations.get((targets[0].role,targets[0].path + location))
            if target is None:
                problems.add('RESOURCE_REFERENCE_UNBOUND')
                continue
            ref_targets[node] = target
            pending.append(target)

    visiting = set()

    def gather(node):
        if node in visiting:
            limited.add('CYCLIC_ASSERTION_NOT_SUPPORTED')
            return
        if node in assertions:
            return
        visiting.add(node)
        for child in node.assertions:
            gather(child)
        if node in ref_targets:
            gather(ref_targets[node])
        visiting.remove(node)
        assertions.add(node)

    for role in entries:
        gather(roots[role])
    return (min(problems, default=None), min(limited, default=None),
            [n.value for n in assertions], [list(e) for e in sorted(evidence)])
