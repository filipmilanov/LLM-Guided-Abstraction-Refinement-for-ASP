% A choice between p and q where the constraint ':- b' prunes the q-branch: 1 answer set.
p :- not q.
q :- not p.

a :- p.
b :- q.

:- b.
