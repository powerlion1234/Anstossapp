# Schneidet aus jedem Foto Kopf und Schultern aus (fuer die Ratespiele)
import json,os,cv2
A='app/src/main/assets/'
photos=json.loads(open(A+'photos.js',encoding='utf-8').read().strip().rstrip(';')[len('window.PHOTOS='):]) or {}
det=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml')
os.makedirs(A+'faces',exist_ok=True); out={}
def crop(img):
    H,W=img.shape[:2]
    found=det.detectMultiScale(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),1.08,5,minSize=(max(24,W//12),)*2)
    if len(found)==0: return None
    x,y,w,h=max(found,key=lambda f:f[2]*f[3])
    # Ausschnitt: etwas Luft ueber dem Kopf, bis knapp unter die Schultern
    cw,ch=int(w*2.2),int(h*2.5); left=max(0,min(W-cw,x+w//2-cw//2)); top=max(0,y-int(h*.55))
    return img[top:top+ch,left:left+cw]
try: man=json.load(open('cache/photos.json',encoding='utf-8'))
except Exception: man={}
for name,f in photos.items():
    if man.get(name,{}).get('quelle')=='EA Sports FC': continue  # ist schon ein Portraet
    img=cv2.imread(A+f)
    part=None if img is None else crop(img)
    if part is None or part.size==0: continue
    t='faces/'+os.path.splitext(os.path.basename(f))[0]+'.jpg'
    cv2.imwrite(A+t,part); out[name]=t
open(A+'faces.js','w',encoding='utf-8').write('window.FACES='+json.dumps(out,ensure_ascii=False)+';')
print('Gesichter erkannt:',len(out),'von',len(photos))
