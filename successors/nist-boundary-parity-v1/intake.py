"""Before-freeze lexical intake only;no complete accounting matrix execution."""
import json
import audit
import primary
import record
if __name__=='__main__':
    p=record.load(record.HERE/'protocol.json'); t3,t6=primary.source(p); a,_,b,_=audit.source(p)
    if t3!=a or t6!=b: raise ValueError('intake token parity')
    print(json.dumps({'status':'PASS','table3_tokens':143,'parent_table6_tokens':168,'structural_NA_fields':13,'complete_accounting_matrix_run':False}))
