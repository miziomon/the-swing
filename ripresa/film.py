import re,sys,glob,os,subprocess
s=open('src/stile_pittorico.py',encoding='utf8').read()
exec(s[s.index('def filmato'):s.index('def main(arg)')])
q=sorted(os.path.abspath(x) for x in glob.glob('render/pittorico/mov_[0-9][0-9].png'))
filmato(q,'bozze/prove/pittorico/movimento.mp4')
