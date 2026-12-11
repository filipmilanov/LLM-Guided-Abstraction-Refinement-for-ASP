% Two independent even-loop guesses (p/q, r/s) feeding derived atoms x, y, z: 4 answer sets.
p :- not q.
q :- not p.

r :- not s.
s :- not r.

x :- p, r.
y :- q.
z :- s, not x.
