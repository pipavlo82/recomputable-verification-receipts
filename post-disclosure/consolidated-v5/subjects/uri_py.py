"""RFC 3986 reference syntax and resolution, with a bounded offline schema URI policy."""
from dataclasses import dataclass, replace
from ipaddress import IPv6Address
import re
from urllib.parse import unquote

UNRESERVED = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~'
ATOM = r"(?:[A-Za-z0-9._~!$&'()*+,;=-]|%[0-9A-Fa-f]{2})"
PCHAR = rf"(?:{ATOM}|[:@])"
REFERENCE = re.compile(
    rf"(?:(?P<scheme>[A-Za-z][A-Za-z0-9+.-]*):)?(?://(?P<authority>[^/?#]*))?"
    rf"(?P<path>(?:{PCHAR}|/)*)"
    rf"(?:\?(?P<query>(?:{PCHAR}|[/?])*))?(?:#(?P<fragment>(?:{PCHAR}|[/?])*))?")
AUTHORITY = re.compile(
    rf"(?:(?P<userinfo>(?:{ATOM}|:)*)@)?"
    rf"(?P<host>\[[^\[\]]+\]|{ATOM}*)(?::(?P<port>[0-9]*))?")
IPV_FUTURE = re.compile(r"v[0-9a-f]+\.[A-Za-z0-9._~!$&'()*+,;=:-]+", re.I | re.ASCII)
NID = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])', re.I | re.ASCII)
URN_PATH = re.compile(rf"(?P<nid>[^:]+):(?P<nss>{PCHAR}(?:{PCHAR}|/)*)")
URN_PART = re.compile(rf"{PCHAR}(?:{PCHAR}|[/?])*")
ANCHOR = re.compile(r'[A-Za-z_][A-Za-z0-9._-]*')


class InvalidURI(ValueError):
    pass


class UnsupportedURI(ValueError):
    pass


@dataclass(frozen=True)
class URI:
    scheme: str | None
    authority: str | None
    path: str
    query: str | None
    fragment: str | None

    def text(self):
        return ((self.scheme + ':' if self.scheme is not None else '')
                + ('//' + self.authority if self.authority is not None else '') + self.path
                + ('?' + self.query if self.query is not None else '')
                + ('#' + self.fragment if self.fragment is not None else ''))


def authority_parts(authority):
    match = AUTHORITY.fullmatch(authority)
    if not match:
        raise InvalidURI('authority')
    user, host, port = match.groups()
    if host.startswith('['):
        literal = host[1:-1]
        if not IPV_FUTURE.fullmatch(literal):
            try:
                if '%' in literal:
                    raise ValueError('zone identifier outside RFC 3986')
                IPv6Address(literal)
            except ValueError as error:
                raise InvalidURI('IP literal') from error
    return user, host, port


def parse(value):
    """Preserve missing versus empty components and validate URI-reference ABNF."""
    match = REFERENCE.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise InvalidURI('URI-reference')
    uri = URI(**match.groupdict())
    if uri.authority is not None:
        authority_parts(uri.authority)
    elif uri.scheme is None and ':' in uri.path.split('/', 1)[0]:
        raise InvalidURI('colon in first relative path segment')
    return uri


def remove_dot_segments(path):
    rest, output = path, []
    while rest:
        if rest.startswith(('../', './')):
            rest = rest.split('/', 1)[1]
        elif rest.startswith('/./'):
            rest = rest[2:]
        elif rest == '/.':
            rest = '/'
        elif rest == '/..' or rest.startswith('/../'):
            rest = '/' + rest[4:]
            if output:
                output.pop()
        elif rest in ('.', '..'):
            break
        else:
            cut = rest.find('/', 1 if rest.startswith('/') else 0)
            output.append(rest if cut < 0 else rest[:cut])
            rest = '' if cut < 0 else rest[cut:]
    return ''.join(output)


def resolve(base, reference):
    """Transform a parsed reference under RFC 3986 §5.2 before normalization."""
    if reference.scheme is not None:
        return replace(reference, path=remove_dot_segments(reference.path))
    if base is None or base.scheme is None:
        raise InvalidURI('missing absolute base')
    if reference.authority is not None:
        return replace(reference, scheme=base.scheme, path=remove_dot_segments(reference.path))
    if not reference.path:
        path = base.path
        query = base.query if reference.query is None else reference.query
    else:
        path = reference.path
        if not path.startswith('/'):
            prefix = '/' if base.authority is not None and not base.path else base.path[:base.path.rfind('/')+1]
            path = prefix + path
        path = remove_dot_segments(path)
        query = reference.query
    return URI(base.scheme, base.authority, path, query, reference.fragment)


def percent_normal(value):
    def replace_escape(match):
        symbol = chr(int(match[0][1:], 16))
        return symbol if symbol in UNRESERVED else match[0].upper()
    return re.sub(r'%[0-9a-fA-F]{2}', replace_escape, value)


def canonical_host(host):
    if host.startswith('['):
        literal = host[1:-1]
        if IPV_FUTURE.fullmatch(literal):
            return '['+literal.lower()+']'
        address = IPv6Address(literal)
        mixed = address.ipv4_mapped
        return '['+('::ffff:'+str(mixed) if mixed else address.compressed)+']'
    return re.sub(r'%[0-9A-F]{2}|[^%]+',
                  lambda m: m[0] if m[0].startswith('%') else m[0].lower(), percent_normal(host))


def schema_address(base, reference, *, declaration=False):
    """Return (resource key, raw fragment) without URI retrieval."""
    ref = parse(reference)
    if declaration and ref.fragment:
        raise InvalidURI('schema resource identifier with nonempty fragment')
    if base and base.startswith('@role:') and ref.scheme is None and ref.authority is None and not ref.path and ref.query is None:
        if declaration:
            raise InvalidURI('schema identifier without authenticated absolute base')
        return base, ref.fragment
    context = None if not base or base.startswith('@role:') else parse(base)
    if ref.scheme is None and context is not None and context.scheme.lower() == 'urn' and (
            ref.authority is not None or ref.path or ref.query is not None):
        raise UnsupportedURI('relative URN operation outside profile')
    # A URN is opaque to this profile; hierarchical path rewriting is inapplicable.
    target = ref if ref.scheme is not None and ref.scheme.lower() == 'urn' else resolve(context, ref)
    scheme = target.scheme.lower()
    if scheme == 'urn':
        match = URN_PATH.fullmatch(target.path)
        if target.authority is not None or not match or not NID.fullmatch(match['nid']):
            raise InvalidURI('URN assigned name')
        if target.query is not None:
            marker, value = target.query[:1], target.query[1:]
            r_part, has_q, q_part = value.partition('?=') if marker == '+' else (value,'','')
            if marker not in ('+', '=') or not URN_PART.fullmatch(r_part) or (has_q and not URN_PART.fullmatch(q_part)):
                raise InvalidURI('URN r/q components')
            raise UnsupportedURI('URN resolution components outside profile')
        nss = re.sub(r'%[0-9a-fA-F]{2}',lambda escape:escape[0].upper(),match['nss'])
        return 'urn:'+match['nid'].lower()+':'+nss, target.fragment
    if scheme not in ('http','https'):
        raise UnsupportedURI('resource URI scheme outside profile')
    if target.authority is None:
        raise InvalidURI('HTTP URI requires authority')
    user, host, port = authority_parts(target.authority)
    if user is not None or not host:
        raise InvalidURI('HTTP resource authority')
    port = (port.lstrip('0') or '0') if port else ''
    authority = canonical_host(host)
    if port and port != ('80' if scheme == 'http' else '443'):
        authority += ':'+port
    query = None if target.query is None else percent_normal(target.query)
    key = URI(scheme,authority,remove_dot_segments(percent_normal(target.path)) or '/',query,None)
    return key.text(), target.fragment


def selector(fragment):
    if not fragment:
        return '', ''
    try:
        decoded = unquote(fragment, encoding='utf-8', errors='strict')
    except UnicodeError as error:
        raise InvalidURI('invalid UTF-8 fragment') from error
    if decoded.startswith('/') and not re.search(r'~(?![01])',decoded):
        return 'pointer', decoded
    if ANCHOR.fullmatch(decoded):
        return 'anchor', decoded
    raise InvalidURI('invalid schema fragment selector')
