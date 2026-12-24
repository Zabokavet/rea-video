// node gfx.js jobs.json : renders each {name,frames,cues,out} to mp4 at 30 fps
const{chromium}=require('playwright'),fs=require('fs'),{spawn}=require('child_process'),path=require('path');
(async()=>{const J=JSON.parse(fs.readFileSync(process.argv[2])),b=await chromium.launch(),geo=JSON.parse(fs.readFileSync(path.join(__dirname,'geo.json')));
const work=async()=>{const p=await b.newPage({viewport:{width:1080,height:1920}});await p.goto('file://'+path.join(__dirname,'gfx.html'));await p.evaluate(g=>init(g),geo);
for(let j;j=J.shift();){if(j.still){for(const s of j.still){await p.evaluate(([n,t,d,q])=>draw(n,t,d,q),[j.name,s*j.frames/30,j.frames/30,j.cues]);await p.screenshot({path:j.out+'_'+s+'.jpg',type:'jpeg',quality:80})}continue}
const f=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-c:v','mjpeg','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-r','30',j.out]);const done=new Promise(r=>f.on('close',r));
for(let i=0;i<j.frames;i++){await p.evaluate(([n,t,d,q])=>draw(n,t,d,q),[j.name,i/30,j.frames/30,j.cues]);const s=await p.screenshot({type:'jpeg',quality:94});if(!f.stdin.write(s))await new Promise(r=>f.stdin.once('drain',r))}f.stdin.end();await done}};
await Promise.all([0,1,2,3].map(work));await b.close()})();
