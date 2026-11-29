import olefile,zlib,struct,sys,glob,os,json
def recs(data):
    i=0;n=len(data);out=[]
    while i+4<=n:
        h=struct.unpack_from('<I',data,i)[0];i+=4
        tag=h&0x3ff;lvl=(h>>10)&0x3ff;sz=h>>20
        if sz==0xfff: sz=struct.unpack_from('<I',data,i)[0];i+=4
        out.append((tag,lvl,data[i:i+sz]));i+=sz
    return out
class Doc: pass
PICS=[]
def open_doc(path):
    o=olefile.OleFileIO(path)
    hdr=o.openstream('FileHeader').read(); comp=hdr[36]&1
    def rd(n):
        d=o.openstream(n).read()
        return zlib.decompress(d,-15) if comp else d
    D=Doc();D.o=o;D.body=recs(rd('BodyText/Section0'));di=recs(rd('DocInfo'))
    D.bins=[]  # list of (storage id, ext, type)
    for tag,l,b in di:
        if tag==0x12: # BIN_DATA
            attr=struct.unpack_from('<H',b,0)[0]; typ=attr&0xf
            if typ==0: # link
                D.bins.append(None)
            else:
                sid=struct.unpack_from('<H',b,2)[0]
                el=struct.unpack_from('<H',b,4)[0]; ext=b[6:6+2*el].decode('utf-16le')
                D.bins.append((sid,ext,(attr>>4)&3))
    return D
def bin_bytes(D,idx):
    e=D.bins[idx-1]; sid,ext,c=e
    name='BinData/BIN%04X.%s'%(sid,ext)
    d=D.o.openstream(name).read()
    if c in (0,2) :
        try: d=zlib.decompress(d,-15)
        except Exception: pass
    return ext,d
# tree
def build_tree(rs):
    root=[];stack=[]  # nodes: dict(tag,lvl,data,kids)
    for tag,l,b in rs:
        n={'tag':tag,'lvl':l,'d':b,'k':[]}
        while stack and stack[-1]['lvl']>=l: stack.pop()
        (stack[-1]['k'] if stack else root).append(n)
        stack.append(n)
    return root
def decode_text(b):
    """returns list of items: str or ('ctl',code)"""
    out=[];i=0;cur=''
    while i+2<=len(b):
        c=struct.unpack_from('<H',b,i)[0]
        if c>=32:
            # surrogate
            if 0xd800<=c<0xdc00 and i+4<=len(b):
                c2=struct.unpack_from('<H',b,i+2)[0]
                cur+=chr(0x10000+((c-0xd800)<<10)+(c2-0xdc00));i+=4;continue
            cur+=chr(c);i+=2
        elif c in (1,2,3,4,5,6,7,8,9,11,12,14,15,16,17,18,19,20,21,22,23):
            if cur: out.append(cur);cur=''
            out.append(('ctl',c));i+=16
        elif c==10: cur+='\n';i+=2
        elif c==24: cur+='-';i+=2
        elif c in (30,31): cur+=' ';i+=2
        else: i+=2
    if cur: out.append(cur)
    return out
def ctl_id(n): return n['d'][:4][::-1].decode('latin1')
def para(n):
    """para node -> dict(inl=[...]) ; inline entries: str | ('eq',script) | ('pic',id) | ('tbl',rows) | ('box',[paras])"""
    txt=None;ctls=[]
    for k in n['k']:
        if k['tag']==0x43: txt=k['d']
        elif k['tag']==0x47: ctls.append(k)
    items=decode_text(txt) if txt else []
    inl=[];ci=0
    # consume ctls in order for extended ctl chars
    for it in items:
        if isinstance(it,str): inl.append(it)
        else:
            if ci<len(ctls):
                inl.append(ctl_obj(ctls[ci]));ci+=1
    # leftover ctls (not in text)
    return {'inl':inl,'lvl':n['lvl']}
def find_all(n,tag):
    r=[]
    for k in n['k']:
        if k['tag']==tag: r.append(k)
        r+=find_all(k,tag)
    return r
def paras_in(n):
    """paragraph nodes directly in list headers under n"""
    r=[]
    def walk(x):
        for k in x['k']:
            if k['tag']==0x42: r.append(k)
            elif k['tag'] in (0x48,0x4c): walk(k)  # list header contains? paragraphs are siblings usually
            else: walk(k)
    walk(n);return r
def ctl_obj(c):
    t=ctl_id(c)
    if t=='eqed':
        for k in c['k']:
            if k['tag']==0x58:
                L=struct.unpack_from('<H',k['d'],4)[0]
                return ('eq',k['d'][6:6+2*L].decode('utf-16le'))
        return ('eq','')
    if t=='gso ' or t=='$pic':
        pics=[]
        def w(x,anc):
            for k in x['k']:
                a=anc
                if k['tag']==0x4c: a=k
                if k['tag']==0x55:
                    b=k['d'];bid=struct.unpack_from('<H',b,71)[0]
                    pts=struct.unpack_from('<8i',b,12+0+0) if False else struct.unpack_from('<8i',b,12)
                    crop=struct.unpack_from('<4i',b,44)
                    cw=ch=None
                    if anc is not None and len(anc['d'])>=36:
                        cw,ch=struct.unpack_from('<II',anc['d'],28)
                    PICS.append({'bid':bid,'crop':crop,'ow':pts[2]-pts[0],'oh':pts[5]-pts[1],'w':cw,'h':ch})
                    pics.append(len(PICS)-1)
                w(k,a)
        w(c,None)
        paras=[para(p) for p in direct_paras(c)]
        return ('gso',pics,paras)
    if t=='tbl ':
        return ('tbl',table(c))
    return ('ctl',t)
def direct_paras(c):
    # paragraphs nested in textbox lists inside c (not within nested ctrl)
    r=[]
    def w(x):
        for k in x['k']:
            if k['tag']==0x42: r.append(k)
            else: w(k)
    w(c);return r
def table(c):
    rows=[];
    # TABLE record: rows count
    tb=[k for k in c['k'] if k['tag']==0x4d]
    cells=[]
    # LIST_HEADER (0x48) followed by paragraphs as siblings at the same level as list header; in tree they're kids of ctrl
    cur=None
    for k in c['k']:
        if k['tag']==0x48:
            d=k['d'];col=struct.unpack_from('<H',d,8)[0];row=struct.unpack_from('<H',d,10)[0];cs=struct.unpack_from('<H',d,12)[0];rs=struct.unpack_from('<H',d,14)[0]
            cur={'r':row,'c':col,'cs':cs,'rs':rs,'p':[]};cells.append(cur)
        elif k['tag']==0x42 and cur is not None:
            cur['p'].append(para(k))
    return cells
