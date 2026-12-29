from bench import rows,base,sf,json
import vosk,sys
vosk.SetLogLevel(-1)
m=vosk.Model(sys.argv[1])
with open(sys.argv[2],'w') as dst:
 for split,name,txt in rows('test')[:50]:
  audio,rate=sf.read(base/split/name,dtype='float32')
  audio=(audio.clip(-1,1)*32767).round().astype('<i2')
  assert abs(audio).max()>100
  rec=vosk.KaldiRecognizer(m,rate)
  rec.AcceptWaveform(audio.tobytes())
  print(json.dumps([split,name,txt,json.loads(rec.FinalResult())['text'],len(audio)/rate],ensure_ascii=False),file=dst,flush=True)
