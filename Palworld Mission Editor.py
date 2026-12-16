# Palworld Mission Editor, version 0.4.0 (Windows Steam offline saves)
from pathlib import Path
import sys,struct,zlib,marshal,hashlib,importlib.abc,importlib.util,os,json,types,dis
if sys.version_info[:2]!=(3,12) or struct.calcsize('P')!=8 or os.name!='nt':
 raise SystemExit('This release needs Windows and 64-bit Python 3.12.')
base=Path(os.environ['LOCALAPPDATA'])/'PalworldMissionEditor'
base.mkdir(exist_ok=True)
configfile=base/'Preferences.json'
try:settings=json.loads(configfile.read_text(encoding='utf-8'))
except (OSError,ValueError):settings={}
def ask_file(title,types):
 from tkinter import Tk,filedialog
 root=Tk();root.withdraw()
 try:return filedialog.askopenfilename(title=title,filetypes=types)
 finally:root.destroy()
def save_settings():configfile.write_text(json.dumps(settings,indent=2),encoding='utf-8')
codec=base/'Codec';codec.mkdir(exist_ok=True)
filename='Palworld-Save-Editor_Windows_1.1.9_d218fd0.exe'
p=Path(settings.get('publisher_exe') or str(Path.home()/'Downloads'/filename))
if not p.is_file():
 chosen=ask_file('Locate the official Palworld Save Editor 1.1.9 download', [('Windows executable','*.exe')])
 if not chosen:raise SystemExit('No release file selected. No save files were opened.')
 p=Path(chosen)
b=p.read_bytes()
if hashlib.sha256(b).hexdigest()!='061366c6057d9c095eaf36521078ef67ea4886540be588dd572d58aee47e3005':
 raise SystemExit('The publisher EXE did not match official release 1.1.9. No save files were opened.')
settings['publisher_exe']=str(p)
i=b.rfind(b'MEI\014\013\012\013\016');magic,n,t,l,py,lib=struct.unpack_from('!8sIIII64s',b,i);start=i+88-n;off=start+t
assets={}
while off<start+t+l:
 m,pos,size,plain,flag,k=struct.unpack_from('!IIIIBc',b,off);name=b[off+18:off+m].rstrip(b'\0').decode();off+=m
 if name not in ('PYZ.pyz','ooz.pyd',r'assets\data\mission_data.json',r'assets\data\pal_data.json',r'assets\data\item_data.json'):continue
 data=b[start+pos:start+pos+size];assets[name]=zlib.decompress(data) if flag else data
 assert len(assets[name])==plain
f=codec/'ooz.pyd'
if not f.exists():f.write_bytes(assets['ooz.pyd'])
assert f.read_bytes()==assets['ooz.pyd']
a=assets['PYZ.pyz'];md=dict(marshal.loads(a[struct.unpack_from('!I',a,8)[0]:]))
def code(name):
 typ,pos,size=md[name]
 return marshal.loads(zlib.decompress(a[pos:pos+size]))
class Reader(importlib.abc.MetaPathFinder,importlib.abc.Loader):
 def find_spec(self,fullname,path=None,target=None):
  if fullname in md and (fullname=='palworld_save_tools' or fullname.startswith('palworld_save_tools.')):
   return importlib.util.spec_from_loader(fullname,self,is_package=md[fullname][0]==1)
 def create_module(self,spec):return None
 def exec_module(self,module):exec(code(module.__name__),module.__dict__)
sys.path.insert(0,str(codec));sys.meta_path.insert(0,Reader())
from palworld_save_tools.palsav import decompress_sav_to_gvas,compress_gvas_to_sav
from palworld_save_tools.gvas import GvasFile
import contextlib,io,copy
def quiet(fn,*args):
 with contextlib.redirect_stdout(io.StringIO()):return fn(*args)
def state(p):
 raw,fmt=quiet(decompress_sav_to_gvas,p.read_bytes());o=GvasFile.read(raw)
 assert o.write()==raw,'The original save did not round-trip byte-for-byte'
 v=o.properties['SaveData']['value']
 ck,ak='CompletedQuestArray_FullRelease','OrderedQuestArray_FullRelease'
 assert ak in v and 'CompletedQuestArray' not in v and 'OrderedQuestArray' not in v
 if ck not in v:v[ck]=dict(array_type='NameProperty',id=None,value=dict(values=[]),type='ArrayProperty')
 c=v[ck]['value']['values'];a=v[ak]['value']['values']
 assert isinstance(c,list) and all(isinstance(x,str) for x in c)
 assert isinstance(a,list) and all(isinstance(x['QuestName']['value'],str) for x in a)
 return raw,fmt,o,ck,ak,c,a
def encoded(o,fmt):
 new=o.write()
 out=quiet(compress_gvas_to_sav,new,fmt)
 same,new_fmt=quiet(decompress_sav_to_gvas,out)
 assert same==new and new_fmt==fmt and GvasFile.read(same).write()==new
 return out

import re, datetime, tempfile, subprocess
from tkinter import Tk, StringVar, ttk, messagebox
from tkinter import filedialog
root_folder=Path(os.environ.get('PALWORLD_MISSION_SAVE_ROOT',str(Path(os.environ['LOCALAPPDATA'])/'Pal/Saved/SaveGames')))
def find_manifest():
 m=os.environ.get('PALWORLD_MISSION_MANIFEST') or settings.get('manifest')
 if m and Path(m).is_file():return Path(m)
 import winreg
 steam=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam'
 try:
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as k:steam=Path(winreg.QueryValueEx(k,'SteamPath')[0])
 except OSError:pass
 libraries=[steam]
 try:
  text=(steam/'steamapps'/'libraryfolders.vdf').read_text(encoding='utf-8-sig')
  libraries.extend(Path(v.replace('\\\\','\\')) for v in re.findall(r'"path"\s+"([^"\r\n]+)"',text))
 except (OSError,ValueError):pass
 for k in libraries:
  p=k/'steamapps'/'common'/'Palworld'/'Manifest_UFSFiles_Win64.txt'
  if p.is_file():return p
 chosen=ask_file('Select Manifest_UFSFiles_Win64.txt in the Palworld installation folder',[('Palworld manifest','Manifest_UFSFiles_Win64.txt')])
 if not chosen:raise SystemExit('No Palworld game manifest selected. No save files were opened.')
 return Path(chosen)
manifest=find_manifest();settings['manifest']=str(manifest);save_settings()
catalog=json.loads(assets[r'assets\data\mission_data.json'])['missions']
installed={line.split('\t',1)[0].removesuffix('.uasset').replace('Pal/Content/','/Game/',1).lower() for line in manifest.read_text(encoding='utf-8-sig').splitlines() if '.uasset\t' in line} if manifest.is_file() else set()
known_saved=set()
palnames={k:x.get('I18n',{}).get('en',k) for k,x in json.loads(assets[r'assets\data\pal_data.json']).items()}
itemnames={k:x.get('I18n',{}).get('en',{}).get('Name',k) for k,x in json.loads(assets[r'assets\data\item_data.json']).items()}
def display_label(label):
 def tag(m):
  kind,key=m.groups()
  if kind=='characterName':return palnames.get(key) or title(key)
  if kind=='itemName':return itemnames.get(key) or title(key)
  if kind=='mapObjectName':return {'PalBoxV2':'Palbox'}.get(key,title(key))
  return title(key)
 return re.sub(r'<[^>]*>', '',re.sub(r'<(\w+) id=\|([^|]+)\|\s*/>',tag,label)).strip()
def title(k):
 v=k.split('_',1)[-1].removeprefix('SubQuest_').removeprefix('MainQuest_').replace('_',' ')
 return re.sub(r'(?<=[a-z])(?=[A-Z])',' ',v)
def recid(r):return r['QuestName']['value']
def starter(k):
 prop=lambda t,v:dict(id=None,value=v,type=t)
 def mapprop(t,v):return dict(key_type='NameProperty',value_type=t,key_struct_type=None,value_struct_type=None,id=None,value=v,type='MapProperty')
 return dict(QuestName=prop('NameProperty',k),BlockIndex=prop('IntProperty',0),IntegerMap=mapprop('IntProperty',[dict(key='CanCompleteFlag_0',value=0)]),StringMap=mapprop('StrProperty',[]))
def prepare(p,mode,keys):
 raw,fmt,obj,ck,ak,c,a=state(p)
 beforec,beforea=copy.deepcopy(c),copy.deepcopy(a)
 originally_missing=ck not in GvasFile.read(raw).properties['SaveData']['value']
 if mode=='all':c.clear();a.clear()
 else:
  assert mode in ('complete','restart') and keys
  valid=set(c)|{recid(x) for x in a}|known_saved
  for k in keys:
   item=catalog.get(k,{})
   bound=item.get('asset_path','').lower() in installed
   supported=item.get('restart_capability',{}).get('supported',False)
   if not bound and k not in valid:raise ValueError(f'{k} has no verified save ID.')
   if mode=='restart' and not (bound and supported) and not any(recid(x)==k and x==starter(k) for x in beforea):raise ValueError(f'{k} has no verified restart template.')
  targets=set(keys)
  c[:]=[x for x in c if x not in targets]
  a[:]=[x for x in a if recid(x) not in targets]
  if mode=='complete':c.extend(sorted(targets))
  else:a.extend(starter(k) for k in sorted(targets))
 if originally_missing and not c:del obj.properties['SaveData']['value'][ck]
 result=encoded(obj,fmt)
 reopened=GvasFile.read(quiet(decompress_sav_to_gvas,result)[0])
 v=reopened.properties['SaveData']['value'];rc=v.get(ck,{}).get('value',{}).get('values',[]);ra=v[ak]['value']['values']
 assert rc==c and ra==a
 summary=(len(beforec),len(beforea),len(rc),len(ra))
 rc[:]=beforec;ra[:]=beforea
 if originally_missing:v.pop(ck,None)
 assert reopened.write()==raw,'Edit changed data outside the mission arrays.'
 return result,summary
def metadata(w):
 try:
  o=GvasFile.read(quiet(decompress_sav_to_gvas,(w/'LevelMeta.sav').read_bytes())[0]).properties['SaveData']['value']
  return [str(o.get(k,{}).get('value','')) for k in ('WorldName','HostPlayerName','HostPlayerLevel')]
 except Exception:return ['', '', '']
def worlds():
 result={}
 for p in sorted(root_folder.glob('*/*')):
  if not re.fullmatch(r'[0-9A-Fa-f]{32}',p.name) or not (p/'Level.sav').is_file() or not (p/'Players').is_dir():continue
  name,host,level=metadata(p)
  result[f'{name or "Unnamed island"}  [{p.name[-8:]}]']=p
 return result
from palworld_save_tools.paltypes import PALWORLD_TYPE_HINTS,PALWORLD_CUSTOM_PROPERTIES
CHAR_CODECS={k:v for k,v in PALWORLD_CUSTOM_PROPERTIES.items() if 'CharacterSaveParameterMap' in k}
num=lambda a,k,d=0: a.get(k,{}).get('value',d)
def scalar(a,k,d=0):
 x=num(a,k,d)
 return x.get('value',d) if isinstance(x,dict) else x
guid=lambda x:str(x).replace('-','').lower()
def world_data(f):
 raw,fmt=quiet(decompress_sav_to_gvas,f.read_bytes())
 o=quiet(GvasFile.read,raw,PALWORLD_TYPE_HINTS,CHAR_CODECS)
 nodes={}
 for r in o.properties['worldSaveData']['value']['CharacterSaveParameterMap']['value']:
  v=r['value']['RawData']['value']
  a=(v.get('object') or {}).get('SaveParameter',{}).get('value',{}) if isinstance(v,dict) else {}
  if not a:continue
  key=r['key'];ik=guid(key['InstanceId']['value'])
  if ik not in nodes:nodes[ik]=(guid(key['PlayerUId']['value']),a)
 return raw,fmt,o,nodes
def dps_data(path):
 raw,fmt=quiet(decompress_sav_to_gvas,path.read_bytes())
 obj=quiet(GvasFile.read,raw)
 nodes={}
 for row in obj.properties['SaveParameterArray']['value']['values']:
  a=row['SaveParameter']['value'];k=row['InstanceId']['value']
  if num(a,'CharacterID','None') in ('','None'):continue
  ik=guid(k['InstanceId']['value'])
  if ik in nodes:raise ValueError('Ambiguous dimensional Pal ID.')
  nodes[ik]=(guid(num(a,'OwnerPlayerUId','')),a)
 return raw,fmt,obj,nodes
profiles={}
def chars(w):
 host=metadata(w)[1]; f=w/'Level.sav'
 world=world_data(f)[3]
 users={key:a for key,a in world.values() if num(a,'IsPlayer',False)}
 result={}
 for f in sorted((w/'Players').glob('*.sav')):
  if not re.fullmatch(r'[0-9A-Fa-f]{32}',f.stem):continue
  uid=f.stem.lower();_raw,_fmt,o,*_=state(f)
  uid=guid(o.properties['SaveData']['value']['PlayerUId']['value'])
  a=users.get(uid,{})
  player=num(a,'NickName','') or (host if uid=='0'*31+'1' else '') or f'Unnamed player [{uid[-8:]}]'
  owned={k:('world',v) for k,(_,v) in world.items() if guid(num(v,'OwnerPlayerUId',''))==uid and num(v,'CharacterID','None') not in ('','None') and not num(v,'IsPlayer',False)}
  ds=f.with_name(f.stem+'_dps.sav'); suffix=''
  if ds.is_file():
   try:
    for k,(owner,v) in dps_data(ds)[3].items():
     if owner==uid or not owner.strip('0'):owned.setdefault(k,('dps',v))
   except Exception:suffix=' (dimensional storage not counted)'
  profiles[f]=(uid,owned)
  lv=scalar(a,'Level',1 if a and num(a,'IsPlayer',False) else None)
  result[f'{player}  |  Lv {lv if lv is not None else "?"}  |  {len(owned)} Pals{suffix}']=f
 return result
def guard_running():
 q=subprocess.run([str(Path(os.environ['WINDIR'])/'System32/tasklist.exe'),'/FO','CSV','/NH'],capture_output=True,text=True,check=True,creationflags=0x08000000)
 if any(re.match(r'"(?:palworld(?:-win64|-wingdk|-windows)?(?:-shipping)?|palserver[^"]*)\.exe"',line,re.I) for line in q.stdout.splitlines()):raise ValueError('Close Palworld or its server before applying a change.')
def sha(b):return hashlib.sha256(b).hexdigest()
SNAPSHOT_MANIFEST='Mission Editor Backup.json'
def save_files(w):
 paths=list(w.glob('*.sav'))+list((w/'Players').glob('*.sav'))
 if not (w/'Level.sav').is_file() or not (w/'Players').is_dir() or not paths or any(not f.is_file() or f.is_symlink() or f.resolve().parent not in (w.resolve(),(w/'Players').resolve()) for f in paths):
  raise ValueError('The island does not have a supported, local save layout.')
 return {f.relative_to(w).as_posix():f for f in paths}
def make_backup(w):
 guard_running()
 files=save_files(w)
 now=datetime.datetime.now().astimezone()
 dest=base/'Backups'/now.strftime('%Y%m%d-%H%M%S-%f')/w.name
 dest.mkdir(parents=True)
 digest={}
 for rel,f in files.items():
  data=f.read_bytes();digest[rel]=sha(data)
  b=dest/rel;b.parent.mkdir(exist_ok=True)
  with b.open('xb') as q:q.write(data);q.flush();os.fsync(q.fileno())
  assert sha(b.read_bytes())==digest[rel]
 assert all(sha(f.read_bytes())==digest[rel] for rel,f in files.items()),'Save changed while making backup.'
 (dest/SNAPSHOT_MANIFEST).write_text(json.dumps(dict(world_id=w.name,created=now.isoformat(),files=digest),indent=2),encoding='utf-8')
 return dest,digest
def stage_bytes(path,data):
 with tempfile.NamedTemporaryFile(prefix='.mission-',suffix='.tmp',dir=path.parent,delete=False) as f:
  temp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
 assert temp.read_bytes()==data
 return temp
def apply(path,result,expected):
 guard_running()
 assert (path.parent.name=='Players' or path.name=='Level.sav') and path.is_file() and not path.is_symlink()
 assert sha(path.read_bytes())==expected,'Save changed after loading. Refresh it and preview again.'
 w=path.parent.parent if path.parent.name=='Players' else path.parent; rel=path.relative_to(w).as_posix()
 snap,checks=make_backup(w)
 assert checks[rel]==expected
 temp=stage_bytes(path,result)
 try:
  guard_running()
  assert all(sha((w/n).read_bytes())==x for n,x in checks.items())
  os.replace(temp,path)
  assert path.read_bytes()==result and all(sha((w/n).read_bytes())==x for n,x in checks.items() if n!=rel)
 finally:
  if temp.exists():temp.unlink()
 return snap
def inspect_backup(w,snap):
 files=save_files(w)
 other=save_files(snap)
 doc=json.loads((snap/SNAPSHOT_MANIFEST).read_text(encoding='utf-8'))
 checks=doc.get('files',{})
 if snap.name!=w.name or doc.get('world_id')!=w.name:
  raise ValueError('That backup belongs to a different island.')
 if set(files)!=set(checks) or set(files)!=set(other):
  raise ValueError('This backup has a different set of save files. No files changed.')
 if not all(re.fullmatch(r'[0-9a-f]{64}',v) and sha(other[k].read_bytes())==v for k,v in checks.items()):
  raise ValueError('Backup verification failed. No files changed.')
 return doc
def restore_backup(w,snap,expected_doc):
 guard_running()
 doc=inspect_backup(w,snap)
 if doc!=expected_doc:raise ValueError('Backup changed after preview.')
 undo,before=make_backup(w);staged={};changed=[]
 try:
  for rel,digest in doc['files'].items():
   data=(snap/rel).read_bytes()
   assert sha(data)==digest
   staged[rel]=stage_bytes(w/rel,data)
  guard_running()
  assert all(sha((w/k).read_bytes())==v for k,v in before.items()),'Current save changed before restore.'
  for rel,tmp in staged.items():
   os.replace(tmp,w/rel);changed.append(rel)
  assert all(sha((w/k).read_bytes())==v for k,v in doc['files'].items())
 except Exception:
  for rel in reversed(changed):
   rollback=(undo/rel).read_bytes();assert sha(rollback)==before[rel]
   os.replace(stage_bytes(w/rel,rollback),w/rel)
  raise
 finally:
  for tmp in staged.values():
   if tmp.exists():tmp.unlink()
 return undo
def build_rows(c,a):
 active={recid(x) for x in a}
 rows={}
 for k,x in catalog.items():
  label=display_label(x.get('i18n',{}).get('en',{}).get('title') or title(k))
  rows[k]=(label,{'main':'Main','sub':'Side','hidden':'Hidden','test':'Test'}.get(x.get('type'),'Other'),x.get('asset_path','').lower() in installed)
 for k in known_saved|set(c)|active:
  if k not in rows:rows[k]=(title(k),'Save record',True)
 paths={x.get('asset_path','').lower() for x in catalog.values()}
 for line in sorted(installed):
  filename=line.rsplit('/',1)[-1]
  if '/blueprint/quest/subquest/' not in line or '/block/' in line or not filename.startswith('bp_subquest_') or line in paths:continue
  suffix=filename.removeprefix('bp_subquest_')
  if any(k.lower()=='sub_'+suffix for k in rows):continue
  rows['Asset: '+filename]=(title(filename).removeprefix('Sub Quest '),'Manifest only',False)
 return rows,{k:('Completed' if k in c else 'Active' if k in active else 'Not started') for k in rows}
import uuid
from palworld_save_tools import paltypes
from palworld_save_tools.gvas import GvasFile
cp={k:v for k,v in paltypes.PALWORLD_CUSTOM_PROPERTIES.items() if any(n in k for n in ('CharacterSaveParameterMap','ItemContainerSaveData','CharacterContainerSaveData','DynamicItemSaveData','GroupSaveDataMap'))}
decompress=decompress_sav_to_gvas;compress=compress_gvas_to_sav;uidstr=guid;value=num
ZERO='0'*32
def transfer_read(path,world=False):
 raw,fmt=quiet(decompress,path.read_bytes())
 g=quiet(GvasFile.read,raw,paltypes.PALWORLD_TYPE_HINTS if world else {},cp if world else {})
 if (copy.deepcopy(g).write(cp) if world else g.write())!=raw:raise ValueError('Unsupported world or player structure: '+path.name)
 return raw,fmt,g
def pack(doc,fmt,world=False):
 return pack_bytes(doc.write(cp if world else {}),fmt)
def pack_bytes(raw,fmt):
 b=quiet(compress,raw,fmt)
 if quiet(decompress,b)!=(raw,fmt):raise ValueError('Output compression verification failed.')
 return b
def sv(o):return o.properties['SaveData']['value']
def world(o):return o.properties['worldSaveData']['value']
def guid_slot(v):return uidstr(v['value']['ID']['value'])
def row_id(r):return guid_slot({'value':r['key']})
def instance(x):return uidstr(x['key']['InstanceId']['value'])
def an(r):return r['value']['RawData']['value']
def pstats(r):return ((an(r).get('object') or {}).get('SaveParameter') or {}).get('value') or {}
def rx(x):return x['value']['values']
def quest_fields(player):
 return [k for k in player if 'QuestArray' in k]
def maprows(w,k):return w[k]['value']
def mapindex(w,k,fn):return {fn(r):r for r in maprows(w,k)}
def templ_name(f):return value(sv(transfer_read(f)[2]),'WorldName','')
def keys_of_group(w,uid):
 found=[]
 for x in maprows(w,'GroupSaveDataMap'):
  d=an(x)
  if any(uidstr(p['player_uid'])==uid for p in d.get('players') or []):found.append(d)
 if len(found)!=1:raise ValueError('Could not identify exactly one guild for the player.')
 return found[0]
def item_keys(q):
 return {k:guid_slot(v) for k,v in q['InventoryInfo']['value'].items() if v.get('struct_type')=='PalContainerId'}
def pal_keys(q):return {k:guid_slot(q[k]) for k in ('OtomoCharacterContainerId','PalStorageContainerId')}
def dynamic_key(z):
 item=z['RawData']['value']['id']
 return (uidstr(item['created_world_id']),uidstr(item['local_id_in_created_world']),item['static_id'])
def own_rows(w,uid):
 return {instance(r):r for r in maprows(w,'CharacterSaveParameterMap') if uidstr(value(pstats(r),'OwnerPlayerUId',''))==uid and value(pstats(r),'CharacterID','None') not in ('','None')}
def player_row(w,uid):
 r=[r for r in maprows(w,'CharacterSaveParameterMap') if uidstr(r['key']['PlayerUId']['value'])==uid and value(pstats(r),'IsPlayer',False)]
 assert len(r)==1
 return r[0]
def known_paths(w):return save_files(w)
def plan(old_player,blank,name,newdir):
 source=old_player.parent.parent
 if source.resolve()==blank.resolve():raise ValueError('Choose a different island as the clean template.')
 if not name.strip() or len(name)>60 or any(ord(x)<32 for x in name):raise ValueError('Enter an island name of 1–60 visible characters.')
 name=name.strip()
 old_hash={n:sha(p.read_bytes()) for n,p in known_paths(source).items()}
 fresh_hash={n:sha(p.read_bytes()) for n,p in known_paths(blank).items()}
 candidates=[p for p in (blank/'Players').glob('*.sav') if re.fullmatch(r'[0-9a-fA-F]{32}',p.stem)]
 if len(candidates)!=1:raise ValueError('The template must have exactly one level-1 character.')
 fresh_player=candidates[0]
 _,pf,op=transfer_read(old_player)
 _,qf,fp=transfer_read(fresh_player)
 _,sf,osw=transfer_read(source/'Level.sav',True)
 tr,tf,fw=transfer_read(blank/'Level.sav',True)
 meta_raw,mf,meta=transfer_read(blank/'LevelMeta.sav')
 md=sv(meta);qa=sv(fp);pa=sv(op)
 uid=uidstr(value(pa,'PlayerUId'));u2=uidstr(value(qa,'PlayerUId'))
 if uid!=u2 or uid!='0'*31+'1':raise ValueError('This preview supports the same local Steam host in both worlds only.')
 if value(md,'HostPlayerLevel')!=1:raise ValueError('The template is not level 1.')
 assert all(not rx(qa[k]) for k in quest_fields(qa) if k.startswith('Completed'))
 assert all(r['BlockIndex']['value']==0 for k in quest_fields(qa) if k.startswith('Ordered') for r in rx(qa[k]))
 oldw=world(osw);neww=world(fw);og=keys_of_group(oldw,uid);ng=keys_of_group(neww,uid)
 if own_rows(neww,uid) or ng.get('base_ids'):raise ValueError('Template has captured Pals or a player base.')
 old_host=player_row(oldw,uid);new_host=player_row(neww,uid); source_pals=own_rows(oldw,uid)
 assert not set(source_pals).intersection(instance(r) for r in maprows(neww,'CharacterSaveParameterMap'))
 assert not any(uidstr(value(pstats(r),'OwnerPlayerUId',''))==uid for r in maprows(neww,'CharacterSaveParameterMap'))
 osp=pal_keys(pa);nsp=pal_keys(qa);osi=item_keys(pa);nsi=item_keys(qa)
 assert osi.keys()==nsi.keys() and osp.keys()==nsp.keys()
 def transfer_containers(mapname,oldids,newids):
  rows=mapindex(oldw,mapname,row_id);refs=mapindex(neww,mapname,row_id); assert set(oldids.values())<=rows.keys() and set(newids.values())<=refs.keys()
  assert not set(oldids.values()).intersection(refs.keys()-set(newids.values()))
  moved=[copy.deepcopy(rows[k]) for k in oldids.values()]
  for r in moved:
   g=r['value'].get('BelongInfo',{}).get('value',{}).get('GroupId')
   if g and uidstr(g['value'])==uidstr(og['group_id']):g['value']=ng['group_id']
   elif g and uidstr(g['value'])!=ZERO:raise ValueError('Container uses a guild not supported by this transfer.')
  maprows(neww,mapname)[:]=[r for r in maprows(neww,mapname) if row_id(r) not in newids.values()]+moved
  return moved
 pcs=transfer_containers('CharacterContainerSaveData',osp,nsp)
 ics=transfer_containers('ItemContainerSaveData',osi,nsi)
 pal_slots={uidstr(s['RawData']['value']['instance_id']) for r in pcs for s in rx(r['value']['Slots'])}-{ZERO}
 if pal_slots!=source_pals.keys():raise ValueError('Some Pals are assigned outside party or Palbox; move them into your Palbox first.')
 dyn=set(); occupied=0
 for r in ics:
  for s in rx(r['value']['Slots']):
   x=s['RawData']['value']; y=x['item'];j=y['dynamic_id'];a=uidstr(j['local_id_in_created_world'])
   if x['count']>0 and y['static_id'] not in ('','None'):occupied+=1
   if a!=ZERO:dyn.add((uidstr(j['created_world_id']),a,y['static_id']))
 dyn_old={dynamic_key(r):r for r in rx(oldw['DynamicItemSaveData'])}
 dyn_new=rx(neww['DynamicItemSaveData'])
 assert dyn<=dyn_old.keys() and not dyn.intersection(dynamic_key(x) for x in dyn_new)
 dyn_new.extend(copy.deepcopy(dyn_old[k]) for k in sorted(dyn))
 dest_group=ng['group_id']
 for old_pal in source_pals.values():
  x=copy.deepcopy(old_pal);g=an(x)
  if uidstr(g['group_id']) not in (ZERO,uidstr(og['group_id'])):raise ValueError('Unsupported Pal group.')
  if uidstr(g['group_id'])!=ZERO:g['group_id']=dest_group
  maprows(neww,'CharacterSaveParameterMap').append(x)
 for handle in og['individual_character_handle_ids']:
  if uidstr(handle['instance_id']) in source_pals:ng['individual_character_handle_ids'].append(copy.deepcopy(handle))
 oldstats=pstats(old_host); newstats=pstats(new_host)
 for k in ('Level','Exp','NickName','FilteredNickName','Hp','FullStomach','ShieldHP','GotStatusPointList','GotExStatusPointList','VoiceID','ExpTableMigrationVersion','TechnologyPoint','TechnologyPoints'):
  if k in oldstats:newstats[k]=copy.deepcopy(oldstats[k])
 for x in ng['players']:
  if uidstr(x['player_uid'])==uid:x['player_info']['player_name']=value(oldstats,'NickName')
 for k in ('PlayerCharacterMakeData','InventoryInfo','OtomoCharacterContainerId','PalStorageContainerId','UnlockedRecipeTechnologyNames','SkinInventoryInfo','bossTechnologyPoint','TechnologyPoint','TechnologyPoints'):
  if k in pa:qa[k]=copy.deepcopy(pa[k])
 md['WorldName']['value']=name;md['HostPlayerName']['value']=value(oldstats,'NickName');md['HostPlayerLevel']['value']=scalar(oldstats,'Level')
 dp=old_player.with_name(old_player.stem+'_dps.sav');dps_count=len(dps_data(dp)[3]) if dp.is_file() else 0
 if dps_count:raise ValueError('Move dimensional Pals into the regular Palbox before making a new island. No transfer was written.')
 local=blank/'LocalData.sav'; fresh_local=local.read_bytes()
 outputs={'Level.sav':pack(fw,tf,True),'LevelMeta.sav':pack(meta,mf),'LocalData.sav':fresh_local,'Players/'+fresh_player.name:pack(fp,qf)}
 if (blank/'WorldOption.sav').exists():outputs['WorldOption.sav']=(blank/'WorldOption.sav').read_bytes()
 if dp.is_file():outputs['Players/'+dp.name]=dp.read_bytes()
 # Verify the outcome entirely before exposing a playable directory.
 targetraw=quiet(decompress,outputs['Level.sav'])[0]
 outworld=world(quiet(GvasFile.read,targetraw,paltypes.PALWORLD_TYPE_HINTS,cp))
 outplayer=sv(quiet(GvasFile.read,quiet(decompress,outputs['Players/'+fresh_player.name])[0]))
 assert own_rows(outworld,uid).keys()==source_pals.keys()
 assert set(item_keys(outplayer).values())==set(osi.values()) and set(pal_keys(outplayer).values())==set(osp.values())
 assert all(k in mapindex(outworld,'ItemContainerSaveData',row_id) for k in osi.values())
 assert all(k in mapindex(outworld,'CharacterContainerSaveData',row_id) for k in osp.values())
 assert dyn<={dynamic_key(x) for x in rx(outworld['DynamicItemSaveData'])}
 assert outplayer['UnlockedRecipeTechnologyNames']==pa['UnlockedRecipeTechnologyNames']
 assert not any(rx(outplayer[k]) for k in quest_fields(outplayer) if k.startswith('Completed'))
 assert outputs['LocalData.sav']==local.read_bytes()
 assert all(sha((source/n).read_bytes())==b for n,b in old_hash.items()) and all(sha((blank/n).read_bytes())==b for n,b in fresh_hash.items())
 newdir.mkdir(parents=True,exist_ok=False)
 for n,b in outputs.items():
  dest=newdir/n;dest.parent.mkdir(exist_ok=True);dest.write_bytes(b);assert dest.read_bytes()==b
 return dict(island=name,level=md['HostPlayerLevel']['value'],pals=len(source_pals),item_slots=occupied,gear_records=len(dyn),tech=len(rx(pa['UnlockedRecipeTechnologyNames'])),starting_missions=[recid(x) for k in quest_fields(qa) if k.startswith('Ordered') for x in rx(qa[k])],original_preserved=True,template_preserved=True,fresh_local_data_preserved=True,gameplay_verified=False)
def publish_new_island(player,template,name):
 guard_running();source=player.parent.parent; parent=source.parent
 if template.parent.resolve()!=parent.resolve():raise ValueError('Use a fresh template on the same Steam account as the selected character.')
 if any(metadata(w)[0].strip().casefold()==name.strip().casefold() for w in parent.iterdir() if (w/'LevelMeta.sav').is_file()):
  raise ValueError('That island name is already in use. Choose a different one.')
 ident=uuid.uuid4().hex.upper()
 if (parent/ident).exists():raise ValueError('The proposed island ID already exists.')
 stage=base/'New Island previews'/ident/ident
 stats=plan(player,template,name,stage);guard_running()
 target=parent/ident;pending=parent/('.staged-'+ident)
 if target.exists() or pending.exists():raise ValueError('The proposed island path already exists.')
 pending.mkdir(exist_ok=False)
 saved=known_paths(stage)
 for rel,f in saved.items():
  dest=pending/rel;dest.parent.mkdir(exist_ok=True)
  b=f.read_bytes()
  with dest.open('xb') as q:q.write(b);q.flush();os.fsync(q.fileno())
  assert dest.read_bytes()==b
 guard_running();pending.rename(target)
 assert all((target/n).read_bytes()==f.read_bytes() for n,f in saved.items())
 (stage.parent/'Transfer verification.json').write_text(json.dumps(dict(stats,target_id=ident),indent=2),encoding='utf-8')
 return stats


def rename_validate(new):
 new=new.strip()
 if not 1<=len(new)<=24 or any(ord(c)<32 or ord(c)==127 for c in new):
  raise ValueError('Use 1 to 24 visible characters.')
 return new
def rename_plan(w,player,kind,new):
 new=rename_validate(new)
 if kind not in ('island','character'):raise ValueError('Unknown rename operation.')
 meta_path=w/'LevelMeta.sav'; meta_raw,mfmt,meta=transfer_read(meta_path)
 ms=sv(meta)
 def meta_edit(key):
  old=ms[key]['value'];ms[key]['value']=new
  candidate=pack(meta,mfmt); ms[key]['value']=old
  assert meta.write()==meta_raw
  reopened=quiet(GvasFile.read,quiet(decompress,candidate)[0])
  assert sv(reopened)[key]['value']==new
  sv(reopened)[key]['value']=old
  assert reopened.write()==meta_raw
  return candidate
 if kind=='island':
  if any(q.resolve()!=w.resolve() and (q/'LevelMeta.sav').is_file() and metadata(q)[0].casefold()==new.casefold() for q in w.parent.iterdir()):
   raise ValueError('Another island already uses that name.')
  return {'LevelMeta.sav':meta_edit('WorldName')}
 if not player or player.parent.resolve()!=(w/'Players').resolve():raise ValueError('Select a character from this island.')
 _raw,_fmt,j=transfer_read(player)
 uid=uidstr(value(sv(j),'PlayerUId'))
 world_path=w/'Level.sav'
 world_raw,fmt,obj=transfer_read(world_path,True)
 info=world(obj)
 stat=pstats(player_row(info,uid)); guild=keys_of_group(info,uid)
 old_main=value(stat,'NickName',None);old_filter=value(stat,'FilteredNickName',None)
 if not isinstance(old_main,str) or not isinstance(old_filter,str) or old_main=='':raise ValueError('Unsupported character name storage.')
 entries=[g for g in guild['players'] if uidstr(g['player_uid'])==uid]
 if len(entries)!=1 or not isinstance(entries[0]['player_info'].get('player_name'),str):
  raise ValueError('Could not verify one character name in the guild.')
 old_guild=entries[0]['player_info']['player_name']
 stat['NickName']['value']=new;stat['FilteredNickName']['value']=new;entries[0]['player_info']['player_name']=new
 candidate=pack(obj,fmt,True)
 verified=quiet(GvasFile.read,quiet(decompress,candidate)[0],PALWORLD_TYPE_HINTS,cp)
 wi=world(verified);vs=pstats(player_row(wi,uid))
 gs=[g for g in keys_of_group(wi,uid)['players'] if uidstr(g['player_uid'])==uid]
 assert len(gs)==1 and value(vs,'NickName')==value(vs,'FilteredNickName')==gs[0]['player_info']['player_name']==new
 vs['NickName']['value']=old_main;vs['FilteredNickName']['value']=old_filter;gs[0]['player_info']['player_name']=old_guild
 assert verified.write(cp)==world_raw,'Unexpected changes to world or character data.'
 out={'Level.sav':candidate}
 if uid=='0'*31+'1':
  out['LevelMeta.sav']=meta_edit('HostPlayerName')
 return out
def rename_commit(w,outputs,old):
 guard_running()
 files=save_files(w)
 if set(files)!=set(old) or any(sha(f.read_bytes())!=old[n] for n,f in files.items()):raise ValueError('Save changed since preview. Reload it and try again.')
 if not outputs.keys()<=files.keys():raise ValueError('Unsupported rename output files.')
 backup,snap=make_backup(w)
 assert snap==old
 staged={};changed=[]
 try:
  for n,b in outputs.items():staged[n]=stage_bytes(files[n],b)
  guard_running()
  assert all(sha(f.read_bytes())==old[n] for n,f in files.items())
  for n,t in staged.items():
   os.replace(t,files[n]);changed.append(n)
  assert all(f.read_bytes()==outputs[n] if n in outputs else sha(f.read_bytes())==old[n] for n,f in files.items())
 except Exception:
  for n in reversed(changed):
   value0=(backup/n).read_bytes()
   assert sha(value0)==old[n]
   os.replace(stage_bytes(files[n],value0),files[n])
  raise
 finally:
  for t in staged.values():
   if t.exists():t.unlink()
 return backup

class App:
 def __init__(self,ui):
  self.ui=ui;ui.title('Palworld Mission Editor 0.4.0');ui.minsize(1000,585);ui.geometry('1150x710')
  style=ttk.Style(ui);style.theme_use('clam');style.configure('Treeview',rowheight=27,background='#f9fbfa',fieldbackground='#f9fbfa',foreground='#172b27');style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'),padding=(10,7),background='#dce9e3',foreground='#123e33');style.configure('TNotebook.Tab',padding=(15,7));style.configure('TButton',padding=(9,5));style.map('Treeview',background=[('selected','#c9e7db')],foreground=[('selected','#123e33')])
  self.sort_key='name';self.reverse=False;self.worlds={};self.players={};self.data={};self.statuses={};self.checked=set();self.file=None;self.digest=''
  m=ttk.Frame(ui,padding=14);m.pack(fill='both',expand=True);self.m=m
  heading=ttk.Frame(m);heading.pack(fill='x');ttk.Label(heading,text='Palworld Mission Editor',font=('Segoe UI',22,'bold')).pack(side='left');credit=ttk.Frame(heading);credit.pack(side='right');ttk.Label(credit,text='Chris Jewell',font=('Segoe UI',11,'bold')).pack(anchor='e');ttk.Label(credit,text='Navy Veteran').pack(anchor='e')
  ttk.Label(m,text='Choose an island and character. Only that character’s mission records are edited.').pack(anchor='w',pady=(0,14))
  launchrow=ttk.Frame(m);launchrow.pack(fill='x',pady=(0,9))
  style.configure('NewIsland.TButton',font=('Segoe UI',12,'bold'),padding=(18,10),background='#166650',foreground='#ffffff')
  style.map('NewIsland.TButton',background=[('active','#1e7960')],foreground=[('active','#ffffff')])
  ttk.Button(launchrow,text='Start New Game with Current Character',style='NewIsland.TButton',command=self.new_island).pack(side='left')
  ttk.Label(launchrow,text='Creates a separate named island. Requires a clean level-1 template.').pack(side='left',padx=12)
  row=ttk.Frame(m);row.pack(fill='x')
  ttk.Label(row,text='Island / save name').pack(side='left');self.world=ttk.Combobox(row,state='readonly',width=31);self.world.pack(side='left',padx=(6,12));self.world.bind('<<ComboboxSelected>>',self.world_changed)
  ttk.Label(row,text='Character').pack(side='left');self.player=ttk.Combobox(row,state='readonly',width=47);self.player.pack(side='left',padx=6);self.player.bind('<<ComboboxSelected>>',self.player_changed)
  ttk.Button(row,text='Refresh saves',command=self.reload).pack(side='right')
  names=ttk.Frame(m);names.pack(fill='x',pady=(6,0))
  ttk.Button(names,text='Rename Island',command=lambda:self.rename_button('island')).pack(side='left',padx=(0,7))
  ttk.Button(names,text='Rename Character',command=lambda:self.rename_button('character')).pack(side='left')
  missions=ttk.Frame(m,padding=5);missions.pack(fill='both',expand=True,pady=(10,0))
  controls=ttk.Frame(missions);controls.pack(fill='x',pady=10)
  ttk.Label(controls,text='Search:').pack(side='left');self.search=StringVar();ttk.Entry(controls,textvariable=self.search,width=36).pack(side='left',padx=6);self.search.trace_add('write',lambda *_:self.render())
  self.filter=ttk.Combobox(controls,state='readonly',width=15,values=('All','Active','Completed','Not started','Unverified'));self.filter.set('All');self.filter.pack(side='left');self.filter.bind('<<ComboboxSelected>>',lambda e:self.render())
  ttk.Button(controls,text='Check editable shown',command=lambda:self.check_shown()).pack(side='left',padx=5)
  ttk.Button(controls,text='Clear checks',command=lambda:self.check_shown(True)).pack(side='left')
  panes=ttk.Panedwindow(missions,orient='horizontal');panes.pack(fill='both',expand=True)
  tbl=ttk.Frame(panes);detail=ttk.Frame(panes,padding=(16,12,8,8));panes.add(tbl,weight=3);panes.add(detail,weight=2)
  ttk.Label(detail,text='Quest Description',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(0,10))
  panel=ttk.Frame(detail);panel.pack(fill='both',expand=True)
  Text=__import__('tkinter').Text
  self.detail=Text(panel,wrap='word',width=31,height=10,padx=9,pady=8,borderwidth=0,highlightthickness=0,font=('Segoe UI',10),background='#edf4f0',foreground='#15362e',state='disabled')
  ds=ttk.Scrollbar(panel,orient='vertical',command=self.detail.yview);ds.pack(side='right',fill='y')
  self.detail.pack(side='left',fill='both',expand=True);self.detail.configure(yscrollcommand=ds.set)
  self.detail.tag_configure('title',font=('Segoe UI',12,'bold'),spacing3=8)
  self.detail.tag_configure('heading',font=('Segoe UI',10,'bold'),spacing1=9,spacing3=4)
  self.tree=ttk.Treeview(tbl,columns=('mark','name','type','state'),show='headings',selectmode='browse')
  for k,label,w in (('mark','Check',65),('name','Mission / Quest',370),('type','Type',92),('state','Progress',112)):
   self.tree.heading(k,text=label,command=lambda col=k:self.order(col));self.tree.column(k,width=w,stretch=k=='name',anchor='w')
  self.tree.tag_configure('completed',background='#e3f4e5',foreground='#14532d')
  self.tree.pack(side='left',fill='both',expand=True);bar=ttk.Scrollbar(tbl,command=self.tree.yview);bar.pack(side='right',fill='y');self.tree.configure(yscrollcommand=bar.set)
  self.tree.bind('<Button-1>',self.toggle);self.tree.bind('<space>',self.key_toggle);self.tree.bind('<<TreeviewSelect>>',lambda e:self.render_details())
  footer=ttk.Frame(m);footer.pack(fill='x',pady=(10,4))
  for k,n in (('complete','Complete Selected'),('restart','Restart Selected'),('all','Restart All')):
   ttk.Button(footer,text=n,command=lambda mode=k:self.change(mode)).pack(side='left',padx=(0,7))
  ttk.Button(footer,text='Restore Backup',command=self.restore_button).pack(side='right',padx=(6,0))
  ttk.Button(footer,text='Back Up Save',command=self.backup_button).pack(side='right')
  self.msg=StringVar();ttk.Label(m,textvariable=self.msg).pack(anchor='w')
  ttk.Label(m,text='Save-file edits only. No rewards, achievements, or world flags are recreated.').pack(anchor='w',pady=(3,0))
  self.reload()
 def reload(self):
  old=self.world.get();self.worlds=worlds();self.world.configure(values=list(self.worlds));self.world.set(old if old in self.worlds else next(iter(self.worlds),''))
  self.world_changed()
 def world_changed(self,event=None):
  old=self.player.get();w=self.worlds.get(self.world.get());self.players={}
  try:self.players=chars(w) if w else {}
  except Exception as e:self.player.configure(values=[]);self.player.set('');self.player_changed();self.msg.set('Island could not be read: '+str(e));return
  self.player.configure(values=list(self.players));self.player.set(old if old in self.players else next(iter(self.players),''))
  self.player_changed()
 def player_changed(self,event=None):
  self.checked.clear();self.file=self.players.get(self.player.get());self.data={};self.statuses={}
  if self.file:
   try:
    _,_,_,_,_,c,a=state(self.file);self.digest=sha(self.file.read_bytes());self.data,self.statuses=build_rows(c,a)
   except Exception as e:
    self.file=None;self.render();self.msg.set(str(e));return
  self.render()
 def render(self):
  if not hasattr(self,'tree'):return
  selection=self.tree.selection();old=selection[0] if selection else ''
  pieces=self.search.get().lower().split();flt=self.filter.get()
  self.tree.delete(*self.tree.get_children())
  ix={'name':0,'type':1}
  def key(z):
   k,v=z; col=self.sort_key
   return ((v[ix[col]].lower() if col in ix else self.statuses[k] if col=='state' else str(k in self.checked) if col=='mark' else k.lower()),k)
  for k,(lab,kind,ok) in sorted(self.data.items(),key=key,reverse=self.reverse):
   st=self.statuses[k]
   if flt=='Unverified' and ok:continue
   if flt not in ('All','Unverified') and st!=flt:continue
   if not all(x in (lab+' '+kind+' '+k).lower() for x in pieces):continue
   self.tree.insert('', 'end',iid=k,values=('☑' if k in self.checked else ('☐' if ok else '—'),lab,kind,st if ok else 'Unverified'),tags=('completed',) if st=='Completed' else ())
  if old and self.tree.exists(old):self.tree.selection_set(old);self.tree.focus(old)
  self.render_details()
  self.msg.set(f'{len(self.data)} listed  •  {len(self.checked)} checked  •  {sum(self.statuses[k]=="Active" for k in self.data)} active  •  {sum(self.statuses[k]=="Completed" for k in self.data)} completed')
 def render_details(self):
  if not hasattr(self,'detail'):return
  rows=self.tree.selection()
  item=rows[0] if rows and rows[0] in self.data else None
  self.detail.configure(state='normal');self.detail.delete('1.0','end')
  if not item:self.detail.insert('end','Select a mission or quest to see its details.')
  else:
   self.detail.insert('end',self.data[item][0]+'\n','title')
   info=catalog.get(item,{}).get('i18n',{}).get('en',{})
   description=display_label(info.get('description') or '')
   objectives=[display_label(x) for x in info.get('objectives',[]) if isinstance(x,str) and x.strip()]
   objectives=[x for x in dict.fromkeys(objectives) if x and x.strip()!=description.strip()]
   if description:self.detail.insert('end',description+'\n')
   if objectives:
    self.detail.insert('end','Objectives\n','heading')
    for x in objectives:self.detail.insert('end','- '+x+'\n')
   if not description and not objectives:self.detail.insert('end','No description is available for this quest in the installed reference catalog.')
  self.detail.configure(state='disabled');self.detail.yview_moveto(0)
 def order(self,col):
  self.reverse=not self.reverse if self.sort_key==col else False
  self.sort_key=col;self.render()
 def rename_button(self,kind):
  from tkinter import simpledialog
  w=self.worlds.get(self.world.get())
  if not w or (kind=='character' and not self.file):return messagebox.showwarning('Choose a save','Select the island and character first.')
  label='Island' if kind=='island' else 'Character'
  current=metadata(w)[0] if kind=='island' else self.player.get().split('  |  ',1)[0]
  selection=self.file
  name=simpledialog.askstring('Rename '+label,'Enter the new name:',initialvalue=current,parent=self.ui)
  if name is None or name.strip()==current:return
  try:
   guard_running();checked={n:sha(f.read_bytes()) for n,f in save_files(w).items()}
   result=rename_plan(w,selection,kind,name)
   if not messagebox.askyesno('Confirm rename',f'Rename {label.lower()} “{current}” to “{name.strip()}”? The save ID will not change. A backup is made first.'):return
   backup=rename_commit(w,result,checked)
   self.reload()
   world_label=next((n for n,p in self.worlds.items() if p==w),None)
   if world_label:self.world.set(world_label);self.world_changed()
   char_label=next((n for n,p in self.players.items() if p==selection),None)
   if char_label:self.player.set(char_label);self.player_changed()
   messagebox.showinfo('Rename verified',f'{label} renamed. Backup:\n{backup}')
  except Exception as e:messagebox.showerror('Rename not applied',str(e) or 'Verification failed.')
 def new_island(self):
  if not self.file:return messagebox.showwarning('Choose a character','Select the island and the character you want to keep.')
  source=self.file
  try:guard_running()
  except Exception as e:return messagebox.showwarning('Close Palworld',str(e))
  choices={k:w for k,w in self.worlds.items() if w.resolve()!=source.parent.parent.resolve() and metadata(w)[2]=='1' and w.parent.resolve()==source.parent.parent.parent.resolve()}
  if not choices:return messagebox.showwarning('A new island template is required','In Palworld, create a level-1 island. Let the opening play, then quit after spawning without doing quests or picking up items. Refresh saves and try again.')
  top=__import__('tkinter').Toplevel(self.ui);top.title('Start New Game with Current Character')
  frame=ttk.Frame(top,padding=17);frame.pack(fill='both',expand=True)
  ttk.Label(frame,text=f'Carry over: {self.player.get()}').grid(row=0,column=0,columnspan=2,sticky='w',pady=4)
  ttk.Label(frame,text='Level-1 template').grid(row=1,column=0,sticky='w',pady=4)
  cb=ttk.Combobox(frame,state='readonly',values=list(choices),width=35);cb.current(0);cb.grid(row=1,column=1,padx=8)
  ttk.Label(frame,text='Name the new island').grid(row=2,column=0,sticky='w',pady=4)
  name=StringVar();entry=ttk.Entry(frame,textvariable=name,width=38);entry.grid(row=2,column=1,padx=8);entry.focus_set()
  ttk.Label(frame,wraplength=460,text='Keeps your level, appearance, Pals, carried and equipped items, and unlocked technology. The template supplies the fresh world and starting missions. Old islands are not changed.').grid(row=3,column=0,columnspan=2,pady=9)
  def create():
   try:
    label=name.get().strip()
    if not label:return messagebox.showwarning('Island name required','Type a name for the new island.',parent=top)
    if not messagebox.askyesno('Create separate island?',f'Create {label} from {cb.get()}? Neither existing island will change.',parent=top):return
    info=publish_new_island(source,choices[cb.get()],label);top.destroy();self.reload()
    messagebox.showinfo('Island created',f'{info["island"]} is in Palworld’s saves. Open it in Palworld. Verified {info["pals"]} Pals, {info["item_slots"]} occupied item slots, and {info["tech"]} tech unlocks. The opening cinematic may not replay.')
   except Exception as e:messagebox.showerror('Island not created',str(e) or 'Save verification failed.',parent=top)
  ttk.Button(frame,text='Create New Island',style='NewIsland.TButton',command=create).grid(row=4,column=0,columnspan=2,pady=6)
 def switch(self,k):
  if not k or not self.data[k][2]:return
  if k in self.checked:self.checked.remove(k)
  else:self.checked.add(k)
  self.tree.set(k,'mark','☑' if k in self.checked else '☐')
  self.msg.set(f'{len(self.data)} listed  •  {len(self.checked)} checked')
 def toggle(self,e):
  if self.tree.identify_column(e.x)=='#1':
   item=self.tree.identify_row(e.y)
   if item:self.tree.selection_set(item);self.tree.focus(item);self.switch(item);self.render_details()
   return 'break'
 def key_toggle(self,e):
  self.switch(self.tree.focus());return 'break'
 def check_shown(self,clear=False):
  if clear:self.checked.clear()
  else:self.checked.update(k for k in self.tree.get_children() if self.data[k][2])
  self.render()
 def backup_button(self):
  w=self.worlds.get(self.world.get())
  if not w:return messagebox.showwarning('Choose an island','Select an island first.')
  try:
   snap,_=make_backup(w)
   messagebox.showinfo('Backup verified',str(snap))
  except Exception as e:messagebox.showerror('Backup not created',str(e) or 'Verification failed.')
 def restore_button(self):
  w=self.worlds.get(self.world.get())
  if not w:return messagebox.showwarning('Choose an island','Select an island first.')
  opts=sorted((base/'Backups').glob('*/'+w.name),reverse=True)
  initial=opts[0] if opts else base
  chosen=filedialog.askdirectory(title='Choose the backed-up island folder',initialdir=initial,mustexist=True)
  if not chosen:return
  snap=Path(chosen)
  try:
   doc=inspect_backup(w,snap)
   if not messagebox.askyesno('Restore this island?',f'{self.world.get()}\nBackup: {doc["created"]}\n\nRestore the whole island and every character from this backup? Later progress will be replaced. The current save will be backed up first.'):return
   undo=restore_backup(w,snap,doc);self.reload()
   messagebox.showinfo('Backup restored',f'Verified all restored files. Pre-restore backup:\n{undo}')
  except Exception as e:messagebox.showerror('Restore not completed',str(e) or 'Verification failed.')
 def change(self,mode):
  if not self.file:messagebox.showwarning('Choose a character','Select a readable island and character first.');return
  if mode!='all' and not self.checked:messagebox.showwarning('Choose missions','Check at least one mission first.');return
  try:
   if sha(self.file.read_bytes())!=self.digest:raise ValueError('Save changed after loading. Click Refresh saves.')
   encoded,summary=prepare(self.file,mode,self.checked)
   scope='all mission progress for this character' if mode=='all' else f'{len(self.checked)} selected mission(s)'
   if not messagebox.askyesno('Preview changes',f'{self.world.get()}\n{self.player.get()}\n\nChange {scope}?\nCompleted: {summary[0]} → {summary[2]}\nActive: {summary[1]} → {summary[3]}\n\nThe original is backed up before writing. Rewards and world triggers are not replayed.'):return
   backup=apply(self.file,encoded,self.digest)
   self.player_changed();messagebox.showinfo('Save updated',f'Verified mission-only changes.\nBackup: {backup}')
  except Exception as e:messagebox.showerror('Change not applied',str(e) or 'Verification failed.')
if __name__=='__main__':
 ui=Tk();a=App(ui)
 if '--check-ui' in sys.argv:
  ui.withdraw();ui.update_idletasks()
  assert a.worlds and a.players and len(a.data)>=120
  assert len(a.tree.get_children())==len(a.data)
  assert a.player.get() and a.file
  assert all('<' not in v[0] and '>' not in v[0] for v in a.data.values())
  assert a.data['Main_DefeatKingWhale'][0]=='Panthalus' and a.data['Main_UnlockPalBox'][0]=='Palbox'
  assert not hasattr(a,'pals')
  assert any(isinstance(x,ttk.Button) and x.cget('text')=='Start New Game with Current Character' for row in a.m.winfo_children() for x in row.winfo_children())
  a.order('name');seq=a.tree.get_children();a.order('name');assert seq==tuple(reversed(a.tree.get_children()))
  a.search.set('first islander');ui.update_idletasks()
  assert 'Main_TutorialStart' in a.tree.get_children()
  a.tree.selection_set('Main_TutorialStart');a.render_details()
  assert a.detail.cget('wrap')=='word' and a.detail.cget('state')=='disabled'
  assert 'Talk to the person near the Great Eagle Statue' in a.detail.get('1.0','end')
  assert 'Objectives\n- Talk' in a.detail.get('1.0','end') and '\\n' not in a.detail.get('1.0','end')
  a.switch('Main_TutorialStart');assert a.checked=={'Main_TutorialStart'}
  a.search.set('');a.check_shown(True);assert not a.checked
  a.statuses['Main_TutorialStart']='Completed';a.render();assert a.tree.item('Main_TutorialStart','tags')==('completed',)
  assert a.tree.tag_configure('completed')['background']=='#e3f4e5'
  assert {'Back Up Save','Restore Backup','Rename Island','Rename Character'} <= {b.cget('text') for box in a.m.winfo_children() for b in box.winfo_children() if isinstance(b,ttk.Button)}
  print('WINDOWS TK PASS',len(a.data),a.world.get(),a.player.get())
  ui.destroy()
 else:ui.mainloop()
