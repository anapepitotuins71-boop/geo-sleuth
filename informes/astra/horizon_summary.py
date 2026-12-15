import json,sys,collections,statistics,math
groups=collections.defaultdict(list)
for line in open(sys.argv[1]):
    x=json.loads(line)
    auto=x['edge']
    vp=x['vp']
    line_ok=auto.get('found') and auto['agreement']>=.75
    vp_ok=bool(vp.get('found') and vp.get('plausible') and vp.get('two_points') and vp.get('focal_px') and 25<=vp['hfov_deg']<=140 and min(v['agreement'] for v in vp['vps'])>=.2)
    agrees=bool(line_ok and vp_ok and abs(auto['row']-vp['row'])<=max(15,.02*x['height']) and abs(auto['roll_deg']-vp['roll_deg'])<=2)
    for k in ('old','vp','agree','corroborated'):
        ok={'old':line_ok or vp_ok,'vp':vp_ok,'agree':agrees,'corroborated':agrees or (vp_ok and not line_ok)}[k]
        y=auto['row'] if line_ok and k!='vp' else vp.get('row')
        groups[(x['families'],k)].append(abs(y-x['truth'])/x['height'] if ok else None)
for k,rs in sorted(groups.items()):
    accepted=[v for v in rs if v is not None]
    print('families',k[0],k[1],len(accepted),'of',len(rs),'err_gt_2pct',sum(v>.02 for v in accepted),'max_fraction',max(accepted,default=None))
