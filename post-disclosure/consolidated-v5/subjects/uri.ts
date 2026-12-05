import { isIPv6 } from 'node:net';

type Components = {
  scheme: string | null, authority: string | null, path: string, query: string | null, fragment: string | null
};
const atom = "(?:[A-Za-z0-9._~!$&'()*+,;=-]|%[0-9a-fA-F]{2})";
const pchar = '(?:' + atom + '|[:@])';
const end = '(?![\\s\\S])';
const refPattern = new RegExp('^(?:([A-Za-z][A-Za-z0-9+.-]*):)?(?://([^/?#]*))?((?:' + pchar +
  '|/)*)(?:\\?((?:' + pchar + '|[/?])*))?(?:#((?:' + pchar + '|[/?])*))?' + end);
const authPattern = new RegExp('^(?:((?:' + atom + '|:)*)@)?(\\[[^\\[\\]]+\\]|' + atom + '*)(?::([0-9]*))?' + end);
const future = /^v[0-9a-f]+\.[A-Za-z0-9._~!$&'()*+,;=:-]+(?![\s\S])/i;
const urnPath = new RegExp('^([^:]+):(' + pchar + '(?:' + pchar + '|/)*)' + end);
const urnPart = new RegExp('^' + pchar + '(?:' + pchar + '|[/?])*' + end);
const nid = /^[a-z0-9][a-z0-9-]{0,30}[a-z0-9](?![\s\S])/i;
export const anchorName = /^[A-Za-z_][A-Za-z0-9._-]*(?![\s\S])/;

export class InvalidURI extends Error {}
export class UnsupportedURI extends Error {}

function authorityParts(value: string) {
  const match = authPattern.exec(value);
  if (!match) throw new InvalidURI('authority');
  const [, user, host, port] = match;
  if (host.startsWith('[')) {
    const literal = host.slice(1,-1);
    if (!future.test(literal) && (literal.includes('%') || !isIPv6(literal))) throw new InvalidURI('IP literal');
  }
  return {user,host,port};
}

export function parse(input: unknown): Components {
  const match = typeof input === 'string' ? refPattern.exec(input) : null;
  if (!match) throw new InvalidURI('URI-reference');
  const [, scheme, authority, path, query, fragment] = match;
  if (authority !== undefined) authorityParts(authority);
  else if (scheme === undefined && path.split('/')[0].includes(':')) throw new InvalidURI('colon in relative first segment');
  return {scheme:scheme ?? null,authority:authority ?? null,path,query:query ?? null,fragment:fragment ?? null};
}

export function render(uri: Components): string {
  return (uri.scheme === null ? '' : uri.scheme + ':') + (uri.authority === null ? '' : '//' + uri.authority) +
    uri.path + (uri.query === null ? '' : '?' + uri.query) + (uri.fragment === null ? '' : '#' + uri.fragment);
}

function removeDotSegments(path: string): string {
  const segments: string[] = [];
  let rest = path;
  while (rest) {
    if (rest.startsWith('../')) rest = rest.slice(3);
    else if (rest.startsWith('./')) rest = rest.slice(2);
    else if (rest.startsWith('/./')) rest = rest.slice(2);
    else if (rest === '/.') rest = '/';
    else if (rest === '/..' || rest.startsWith('/../')) {
      rest = '/' + rest.slice(4);
      segments.pop();
    } else if (rest === '.' || rest === '..') break;
    else {
      const boundary = rest.indexOf('/',rest.startsWith('/') ? 1 : 0);
      segments.push(boundary === -1 ? rest : rest.slice(0,boundary));
      rest = boundary === -1 ? '' : rest.slice(boundary);
    }
  }
  return segments.join('');
}

export function resolve(base: Components | null, ref: Components): Components {
  if (ref.scheme !== null) return {...ref,path:removeDotSegments(ref.path)};
  if (base?.scheme == null) throw new InvalidURI('missing absolute base');
  if (ref.authority !== null) return {...ref,scheme:base.scheme,path:removeDotSegments(ref.path)};
  if (!ref.path) return {...base,query:ref.query ?? base.query,fragment:ref.fragment};
  const directory = base.authority !== null && !base.path ? '/' : base.path.slice(0,base.path.lastIndexOf('/')+1);
  const path = ref.path.startsWith('/') ? ref.path : directory + ref.path;
  return {scheme:base.scheme,authority:base.authority,path:removeDotSegments(path),query:ref.query,fragment:ref.fragment};
}

function percentNormal(text: string): string {
  return text.replace(/%[0-9a-fA-F]{2}/g, escape => {
    const decoded = String.fromCharCode(parseInt(escape.slice(1),16));
    return /^[A-Za-z0-9._~-]$/.test(decoded) ? decoded : escape.toUpperCase();
  });
}

function ipv6Key(literal: string): string {
  const toHextets = (chunk: string) => chunk === '' ? [] : chunk.split(':').flatMap(part => {
    if (!part.includes('.')) return [parseInt(part,16)];
    const bytes = part.split('.').map(Number);
    return [(bytes[0] << 8) | bytes[1],(bytes[2] << 8) | bytes[3]];
  });
  const [left,right] = literal.split('::').map(toHextets);
  const words = right === undefined ? left : [...left,...Array(8-left.length-right.length).fill(0),...right];
  if (words.slice(0,5).every(w => w === 0) && words[5] === 0xffff)
    return '::ffff:' + [words[6] >> 8,words[6] & 255,words[7] >> 8,words[7] & 255].join('.');
  let start = -1, longest = 1;
  for (let i=0;i<words.length;) {
    if (words[i] !== 0) { i++; continue; }
    let stop = i+1;
    while (words[stop] === 0) stop++;
    if (stop-i > longest) { start=i; longest=stop-i; }
    i=stop;
  }
  const hex = words.map(w => w.toString(16));
  return start < 0 ? hex.join(':') : hex.slice(0,start).join(':')+'::'+hex.slice(start+longest).join(':');
}

function canonicalHost(host: string): string {
  if (host.startsWith('[')) {
    const literal = host.slice(1,-1);
    return '['+(future.test(literal) ? literal.toLowerCase() : ipv6Key(literal))+']';
  }
  return percentNormal(host).replace(/%[0-9A-F]{2}|[^%]+/g, token => token.startsWith('%') ? token : token.toLowerCase());
}

export function schemaAddress(base: string, input: unknown, declaration=false): [string,string | null] {
  const ref = parse(input);
  if (declaration && ref.fragment) throw new InvalidURI('schema resource identifier with nonempty fragment');
  const privateRole = base.startsWith('@role:');
  if (privateRole && ref.scheme === null && ref.authority === null && !ref.path && ref.query === null) {
    if (declaration) throw new InvalidURI('schema identifier without authenticated absolute base');
    return [base,ref.fragment];
  }
  const context = base && !privateRole ? parse(base) : null;
  if (ref.scheme === null && context?.scheme?.toLowerCase() === 'urn' && (ref.authority !== null || ref.path || ref.query !== null))
    throw new UnsupportedURI('relative URN operation outside profile');
  const target = ref.scheme?.toLowerCase() === 'urn' ? ref : resolve(context,ref);
  const scheme = target.scheme!.toLowerCase();
  if (scheme === 'urn') {
    const name = urnPath.exec(target.path);
    if (target.authority !== null || !name || !nid.test(name[1])) throw new InvalidURI('URN assigned name');
    if (target.query !== null) {
      const marker = target.query[0], component = target.query.slice(1);
      const separator = marker === '+' ? component.indexOf('?=') : -1;
      const initial = separator < 0 ? component : component.slice(0,separator);
      if (!['+','='].includes(marker) || !urnPart.test(initial) || (separator >= 0 && !urnPart.test(component.slice(separator+2))))
        throw new InvalidURI('URN r/q components');
      throw new UnsupportedURI('URN resolution components outside profile');
    }
    const nss = name[2].replace(/%[0-9a-fA-F]{2}/g,escape => escape.toUpperCase());
    return ['urn:'+name[1].toLowerCase()+':'+nss,target.fragment];
  }
  if (scheme !== 'http' && scheme !== 'https') throw new UnsupportedURI('resource URI scheme outside profile');
  if (target.authority === null) throw new InvalidURI('HTTP URI requires authority');
  const parts = authorityParts(target.authority);
  if (parts.user !== undefined || !parts.host) throw new InvalidURI('HTTP resource authority');
  const port = parts.port ? parts.port.replace(/^0+/,'') || '0' : '';
  const authority = canonicalHost(parts.host) + (port && port !== (scheme === 'http' ? '80' : '443') ? ':'+port : '');
  const query = target.query === null ? null : percentNormal(target.query);
  const key = {scheme,authority,path:removeDotSegments(percentNormal(target.path)) || '/',query,fragment:null};
  return [render(key),target.fragment];
}

export function selector(fragment: string | null): [string,string] {
  if (!fragment) return ['',''];
  let decoded: string;
  try { decoded = decodeURIComponent(fragment); }
  catch { throw new InvalidURI('invalid UTF-8 fragment'); }
  if (decoded.startsWith('/') && !/~(?![01])/.test(decoded)) return ['pointer',decoded];
  if (anchorName.test(decoded)) return ['anchor',decoded];
  throw new InvalidURI('invalid schema fragment selector');
}
