"""Google AI Studio (Gemini TTS) narration. google_voice.py OUT.wav --voice NAME [--from A --to B] [--model M]
The key is never read here: the environment's network secret adds x-goog-api-key to the request."""
import argparse,base64,json,os,sys,time,urllib.request,urllib.error,wave
H=os.path.dirname(os.path.abspath(__file__));a=argparse.ArgumentParser();a.add_argument('out');a.add_argument('--voice',default='Charon');a.add_argument('--model',default='gemini-3.8-flash-tts');a.add_argument('--from',dest='f',type=int,default=0);a.add_argument('--to',type=int,default=0);A=a.parse_args()
S=json.load(open(H+'/segments.json'))[A.f:A.to+1]
txt='Read aloud in Haitian Creole, as a calm, serious male documentary narrator, clear and unhurried:\n\n'+'\n'.join(s['say'] for s in S)
body={'contents':[{'parts':[{'text':txt}]}],'generationConfig':{'responseModalities':['AUDIO'],'speechConfig':{'voiceConfig':{'prebuiltVoiceConfig':{'voiceName':A.voice}}}}}
try:r=json.load(urllib.request.urlopen(urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{A.model}:generateContent',json.dumps(body).encode(),{'content-type':'application/json','x-goog-api-key':'placeholder'}),timeout=110))
except urllib.error.HTTPError as e:sys.exit(f'HTTP {e.code}: '+json.loads(e.read())['error']['message'][:300])
d=r['candidates'][0]['content']['parts'][0]['inlineData'];w=wave.open(A.out,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(base64.b64decode(d['data']));w.close();print('ok',d['mimeType'],A.out)
