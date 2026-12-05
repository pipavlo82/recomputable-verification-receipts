// Independently structured reduced candidate. Bun runs this file directly.
import { createHash } from "node:crypto";

type Table = Record<string, any>;
const vocabulary = ["VERIFIED", "REFUTED", "UNVERIFIABLE"];
const dialect = "https://json-schema.org/draft/2020-12/schema";
const digest = (data: Uint8Array) => createHash("sha256").update(data).digest("hex");
const bytes = (hex: string) => Buffer.from(hex, "hex");
const numberToken = Symbol("decoded schema number");
const isNumberToken = (value: unknown): value is { lexeme: string } =>
  typeof value === "object" && value !== null && Object.hasOwn(value, numberToken);
const object = (value: unknown): value is Table =>
  typeof value === "object" && value !== null && !Array.isArray(value) && !isNumberToken(value);
const hashString = (value: unknown) => typeof value === "string" && value.length === 64 && !/[^0-9a-f]/.test(value);
const owns = (value: Table, key: string) => Object.hasOwn(value, key);

function decode(hex: string, identity = true, duplicates = "strict"): any {
  const data = bytes(hex);
  if (data.subarray(0, 3).equals(bytes("efbbbf"))) throw new SyntaxError("BOM");
  const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(data);
  let offset = 0;
  const skip = () => {
    while (offset < text.length && " \r\n\t".includes(text[offset])) offset++;
  };
  const take = (token: string) => {
    skip();
    if (text[offset] !== token) return false;
    offset++;
    return true;
  };
  const need = (token: string) => {
    if (!take(token)) throw new SyntaxError("missing delimiter");
  };
  const string = () => {
    skip();
    const match = /^"(?:[^"\\\u0000-\u001f]|\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4}))*"/.exec(text.slice(offset));
    if (!match) throw new SyntaxError("string");
    offset += match[0].length;
    const value: string = JSON.parse(match[0]);
    for (const character of value) {
      const point = character.codePointAt(0)!;
      if (point >= 0xd800 && point <= 0xdfff) throw new SyntaxError("surrogate");
    }
    return value;
  };
  const value = (): any => {
    skip();
    if (text[offset] === '"') return string();
    if (take("{")) {
      const result: Table = Object.create(null);
      if (take("}")) return result;
      do {
        const key = string();
        const seen = owns(result, key);
        if (seen && duplicates === "strict") throw new SyntaxError("duplicate");
        need(":");
        const selected = value();
        if (!seen || duplicates !== "first") result[key] = selected;
      } while (take(","));
      need("}");
      return result;
    }
    if (take("[")) {
      const result = [];
      if (take("]")) return result;
      do { result.push(value()); } while (take(","));
      need("]");
      return result;
    }
    const scalar = /^(?:true|false|null|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)/.exec(text.slice(offset));
    if (!scalar) throw new SyntaxError("value");
    offset += scalar[0].length;
    if (/^-?[0-9]/.test(scalar[0])) {
      if (identity) throw new SyntaxError("number");
      return { [numberToken]: true, lexeme: scalar[0] };
    }
    return JSON.parse(scalar[0]);
  };
  const result = value();
  skip();
  if (offset !== text.length) throw new SyntaxError("trailing bytes");
  return result;
}

function scalarCompare(a: string, b: string): number {
  const left = Array.from(a, c => c.codePointAt(0)!);
  const right = Array.from(b, c => c.codePointAt(0)!);
  for (let i = 0; i < Math.min(left.length, right.length); i++) {
    if (left[i] !== right[i]) return left[i] - right[i];
  }
  return left.length - right.length;
}

function canonical(value: any): string {
  if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
  if (object(value)) {
    const keys = Object.keys(value).sort(scalarCompare);
    return "{" + keys.map(k => JSON.stringify(k) + ":" + canonical(value[k])).join(",") + "}";
  }
  return JSON.stringify(value);
}

const identity = (value: any) => digest(Buffer.from(canonical(value)));
const hex = (value: any) => Buffer.from(canonical(value)).toString("hex");
const closed = (value: any, keys: string[]) =>
  object(value) && Object.keys(value).length === keys.length && keys.every(key => owns(value, key));

export { decode, canonical, digest, bytes, object, hashString, owns, isNumberToken, scalarCompare };
