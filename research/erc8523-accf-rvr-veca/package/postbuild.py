from collect import *
for arg in ('check','vectors','check'):
    name='node-postbuild-'+arg if arg!='check' else ('node-rebuilt-check' if (O/'node-postbuild-check.out').exists() else 'node-postbuild-check')
    run(name,['node','accf.mjs',arg],A/'tools')
run('tracked-input-diff',['git','diff','--exit-code','HEAD','--','assets','ERCS'],A)
trust='29155372c6a16f23d1bc2091f2f3671c51e0da4c'
from source_archive import archive
archive(V,trust,['LICENSE','src/erc8404','fixtures/erc8404','evidence/erc8404/core','src/v2/crypto.mjs','research/formal-v1/crypto/package.json','research/formal-v1/crypto/package-lock.json'],U/'veca.zip')
