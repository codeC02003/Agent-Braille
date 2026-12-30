import sys,json;sys.path.insert(0,'../m1')
from decode import decode
o,f=decode(open(sys.argv[1],'rb').read());print(json.dumps([x for x in o if x['kind']=='rect' and x['w']<900]))
