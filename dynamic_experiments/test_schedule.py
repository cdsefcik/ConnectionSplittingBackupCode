import importlib.util
from pathlib import Path
path=Path(__file__).resolve().parents[1]/'emulation/dynamic_loss.py'
spec=importlib.util.spec_from_file_location('dynamic_loss',path)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
a=m.schedule(2,0.5,0.8,500,123,'ar1')
assert a==m.schedule(2,0.5,0.8,500,123,'ar1')
assert len(a)==500 and all(0<=x<=100 for x in a)
assert abs(sum(a)/len(a)-2)<1e-8
assert m.schedule(0,0,0.8,10,3,'constant')==[0.]*10
print('schedule tests passed')
