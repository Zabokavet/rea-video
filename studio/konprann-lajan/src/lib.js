import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {TextGeometry} from 'three/examples/jsm/geometries/TextGeometry.js';
import {FontLoader} from 'three/examples/jsm/loaders/FontLoader.js';
import {TTFLoader} from './TTFLoader.js';
export {THREE};
export const C={navy:'#081426',black:'#05070B',white:'#FFFFFF',gold:'#F5C542',yellow:'#FFD84D',red:'#E63946',blue:'#1677FF'};
export const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), mix=(a,b,k)=>a+(b-a)*k;
export const P=(t,a,d)=>cl((t-a)/d);
export const out=x=>1-Math.pow(1-x,3), io=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2, inn=x=>x*x*x;
export const back=x=>x<=0?0:x>=1?1:1+2.7*Math.pow(x-1,3)+1.7*Math.pow(x-1,2);
export const rnd=i=>{const s=Math.sin(i*127.1+11.7)*43758.5453;return s-Math.floor(s)};
export const V=(x,y,z)=>new THREE.Vector3(x,y,z);
export const mat=(color,m=0,r=.5,o={})=>new THREE.MeshStandardMaterial({color,metalness:m,roughness:r,...o});
export const M={gold:()=>mat('#f2b92e',1,.24),navy:()=>mat('#16305c',.25,.38),dark:()=>mat('#0d1b33',.4,.45),white:()=>mat('#eef3fb',.05,.35),red:()=>mat('#e63946',.2,.35),blue:()=>mat('#1677ff',.25,.3),
 glass:(c='#9cc4ff',o=.2)=>new THREE.MeshStandardMaterial({color:c,transparent:true,opacity:o,roughness:.06,metalness:.1,depthWrite:false,side:THREE.DoubleSide})};
export function mesh(g,m,x=0,y=0,z=0,parent){const o=new THREE.Mesh(g,m);o.position.set(x,y,z);o.castShadow=!m.transparent;o.receiveShadow=true;parent&&parent.add(o);return o}
export const box=(w,h,d,r,m,x,y,z,p)=>mesh(new RoundedBoxGeometry(w,h,d,3,Math.min(r,w/2.01,h/2.01,d/2.01)),m,x,y,z,p);
export const cyl=(a,b,h,m,x,y,z,p,s=40)=>mesh(new THREE.CylinderGeometry(a,b,h,s),m,x,y,z,p);
export const sph=(r,m,x,y,z,p)=>mesh(new THREE.SphereGeometry(r,28,20),m,x,y,z,p);
export const grp=(p,x=0,y=0,z=0)=>{const g=new THREE.Group();g.position.set(x,y,z);p&&p.add(g);return g};
export function ctex(w,h,draw){const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');draw(x,w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;t.redraw=d=>{d(x,w,h);t.needsUpdate=true};return t}
export function rr(x,a,b,w,h,r){x.beginPath();x.roundRect(a,b,w,h,r)}
let FONT;
export async function loadFont(){const b=await(await fetch('/fonts/Sora-800.ttf')).arrayBuffer();FONT=new FontLoader().parse(new TTFLoader().parse(b))}
export function text3(s,size,depth,m,p){const g=new TextGeometry(s,{font:FONT,size,depth,curveSegments:10,bevelEnabled:true,bevelThickness:size*.04,bevelSize:size*.025,bevelSegments:4});g.computeBoundingBox();const b=g.boundingBox;g.translate(-(b.max.x+b.min.x)/2,-(b.max.y+b.min.y)/2,-(b.max.z+b.min.z)/2);return mesh(g,m,0,0,0,p)}
// ---- logo mark: K = pillar + rising arrow + open page, in a 100-unit box
export function mark(x,cx,cy,s,o={}){x.save();x.translate(cx,cy);x.scale(s/100,s/100);
 if(!o.bare){const g=x.createLinearGradient(-50,-50,50,50);g.addColorStop(0,'#16345f');g.addColorStop(1,'#081426');x.fillStyle=g;x.beginPath();x.arc(0,0,50,0,7);x.fill();x.lineWidth=5;x.strokeStyle=C.gold;x.beginPath();x.arc(0,0,46,0,7);x.stroke()}
 x.fillStyle=o.a||C.white;x.beginPath();x.roundRect(-25,-27,12,54,3);x.fill();
 x.beginPath();x.moveTo(-8,3);x.lineTo(1,-6);x.lineTo(25,20);x.lineTo(25,27);x.lineTo(14,27);x.closePath();x.fill();
 x.fillStyle=o.b||C.gold;x.beginPath();x.moveTo(-8,3);x.lineTo(-8,-12);x.lineTo(10,-29.5+4);x.lineTo(3,-32);x.lineTo(29,-32);x.lineTo(29,-6);x.lineTo(21.5,-14);x.lineTo(1,6);x.lineTo(-3,7);x.closePath();x.fill();x.restore()}
export function markShapes(){const s=(pts)=>{const h=new THREE.Shape();pts.forEach(([a,b],i)=>i?h.lineTo(a/100,-b/100):h.moveTo(a/100,-b/100));return h};
 return[s([[-25,-27],[-13,-27],[-13,27],[-25,27]]),s([[-8,3],[1,-6],[25,20],[25,27],[14,27]]),s([[-8,3],[-8,-12],[10,-25.5],[3,-32],[29,-32],[29,-6],[21.5,-14],[1,6]])]}
export function logoCoin(p,R=1){const g=grp(p);const d=cyl(R,R,.16*R,mat('#05122b',.1,.85,{envMapIntensity:.5}),0,0,0,g,72);d.rotation.x=Math.PI/2;mesh(new THREE.TorusGeometry(R*.95,.07*R,18,80),M.gold(),0,0,0,g);
 markShapes().forEach((s,i)=>{const e=new THREE.ExtrudeGeometry(s,{depth:.07,bevelEnabled:true,bevelSize:.006,bevelThickness:.012,bevelSegments:3});const o=mesh(e,i==2?mat('#ee9f12',.15,.6,{emissive:'#7a4a00',emissiveIntensity:.35,envMapIntensity:.6}):mat('#eef3fb',.05,.6,{envMapIntensity:.7}),-.02*R,0,.08*R,g);o.scale.setScalar(R*1.75)});return g}
let coinTex;
export function coin(p,R=.3){coinTex??=ctex(256,256,(x)=>{x.fillStyle='#f2b92e';x.fillRect(0,0,256,256);x.strokeStyle='#b57d10';x.lineWidth=8;x.beginPath();x.arc(128,128,98,0,7);x.stroke();x.fillStyle='#8d5d05';x.font='800 150px Sora';x.textAlign='center';x.textBaseline='middle';x.fillText('$',128,136);x.fillStyle='#ffe58a';x.fillText('$',124,131)});
 const g=grp(p),s=M.gold(),f=mat('#ffffff',.75,.3,{map:coinTex});const m=new THREE.Mesh(new THREE.CylinderGeometry(R,R,R*.2,44),[s,f,f]);m.castShadow=true;m.rotation.set(Math.PI/2,Math.PI/2,0,'XYZ');g.add(m);mesh(new THREE.TorusGeometry(R*.95,R*.1,10,44),s,0,0,0,g);return g}
let billTex;
export function bill(p,w=1.5){billTex??=ctex(1024,460,(x,W,H)=>{const g=x.createLinearGradient(0,0,W,H);g.addColorStop(0,'#f8dd86');g.addColorStop(1,'#e2ab2b');x.fillStyle=g;x.fillRect(0,0,W,H);x.strokeStyle='#0a1c38';x.lineWidth=10;rr(x,26,26,W-52,H-52,26);x.stroke();x.lineWidth=2;x.globalAlpha=.35;for(let i=0;i<26;i++){x.beginPath();x.arc(W/2,H/2,20+i*17,0,7);x.stroke()}x.globalAlpha=1;x.fillStyle='#0a1c38';x.beginPath();x.arc(W/2,H/2,140,0,7);x.fill();x.fillStyle='#ffd84d';x.font='800 84px Sora';x.textAlign='center';x.textBaseline='middle';x.fillText('$100',W/2,H/2+6);x.fillStyle='#0a1c38';x.font='800 70px Sora';x.fillText('100',130,96);x.fillText('100',W-130,H-90)});
 const G=new THREE.PlaneGeometry(w,w*.45,24,6);const m=new THREE.Mesh(G,mat('#ffffff',.1,.55,{map:billTex,side:THREE.DoubleSide}));m.castShadow=true;p&&p.add(m);const base=G.attributes.position.array.slice();m.wave=(ph,a)=>{const q=G.attributes.position;for(let i=0;i<q.count;i++)q.setZ(i,Math.sin(base[i*3]*3.2/w*1.5+ph)*a);q.needsUpdate=true;G.computeVertexNormals()};return m}
// ---- jointed character
export function person(p,shirt='#1677ff',pants='#1b2c4d'){const g=grp(p),sk=mat('#7a4a2b',0,.6),sh=mat(shirt,.02,.6),pa=mat(pants,.02,.7),bl=mat('#0b0b10',0,.7),wh=mat('#ffffff',.05,.5);
 const cap=(r,l,m,par)=>{const o=mesh(new THREE.CapsuleGeometry(r,l,6,18),m,0,-l/2,0,par);return o};
 const hip=grp(g,0,.92,0),tor=grp(hip);const body=mesh(new THREE.CapsuleGeometry(.2,.36,8,24),sh,0,.32,0,tor);body.scale.set(.85,1,1.12);
 const nk=cyl(.07,.08,.14,sk,0,.68,0,tor);const head=grp(tor,0,.9,0);const hd=sph(.19,sk,0,0,0,head);hd.scale.set(.96,1.1,.94);
 const hair=mesh(new THREE.SphereGeometry(.203,28,18,0,7,0,1.45),bl,-.022,.035,0,head);hair.rotation.z=.32;
 for(const s of[-1,1]){sph(.034,wh,.152,.035,.07*s,head);sph(.02,bl,.177,.035,.07*s,head);sph(.045,sk,0,-.01,.185*s,head)}
 const sm=mesh(new THREE.TorusGeometry(.05,.011,8,20,Math.PI),wh,.176,-.06,0,head);sm.rotation.set(0,Math.PI/2,Math.PI);
 const limb=(par,x,y,z,r,l1,l2,m1,m2)=>{const a=grp(par,x,y,z);cap(r,l1,m1,a);const b=grp(a,0,-l1,0);cap(r*.86,l2,m2,b);const e=grp(b,0,-l2,0);return[a,b,e]};
 const L=[-1,1].map(s=>limb(hip,0,0,.1*s,.088,.4,.38,pa,pa)),A=[-1,1].map(s=>limb(tor,0,.55,.27*s,.062,.26,.25,sh,sk));
 L.forEach(l=>box(.27,.1,.13,.045,wh,.06,-.05,0,l[2]));A.forEach(a=>sph(.068,sk,0,-.02,0,a[2]));
 return{g,hip,tor,head,L,A,run(ph,k=1){[0,1].forEach(i=>{const q=ph+i*Math.PI;L[i][0].rotation.z=Math.sin(q)*.85*k+.12;L[i][1].rotation.z=-(.25+Math.max(0,Math.cos(q))*1.35)*k;A[i][0].rotation.z=-Math.sin(q)*.9*k;A[i][1].rotation.z=1.45*k});hip.position.y=.92+Math.abs(Math.sin(ph))*.07*k;tor.rotation.z=-.2*k},
  sit(b){hip.position.y=.62;tor.rotation.z=.3;L.forEach((l,i)=>{l[0].rotation.z=1.5+(i?.12:0);l[1].rotation.z=-1.15-(i?.25:0)});A.forEach((a,i)=>{a[0].rotation.set((i?-1:1)*.42,0,-.05);a[1].rotation.set((i?-1:1)*-.1,0,1.15)});head.rotation.z=-.18+Math.sin(b)*.05}}}
