import { InvalidURI, UnsupportedURI, parse, render, resolve, schemaAddress, selector } from './uri.ts';

function run(row: {mode:string,input:any,base:string}): unknown {
  try {
    if (row.mode==='parse') {
      const uri=parse(row.input);
      return [uri.scheme,uri.authority,uri.path,uri.query,uri.fragment];
    }
    if (row.mode==='resolve') return render(resolve(parse(row.base),parse(row.input)));
    if (row.mode==='selector') return selector(row.input);
    return schemaAddress(row.base,row.input,row.mode==='id');
  } catch (error) {
    if (error instanceof InvalidURI) return 'INVALID_URI';
    if (error instanceof UnsupportedURI) return 'UNSUPPORTED_URI';
    throw error;
  }
}

console.log(JSON.stringify(JSON.parse(await Bun.stdin.text()).map(run)));
