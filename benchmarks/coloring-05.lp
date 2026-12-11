% coloring-05.lp -- coloring (size 5)

r1 :- not g1, not b1.
g1 :- not r1, not b1.
b1 :- not r1, not g1.
r2 :- not g2, not b2.
g2 :- not r2, not b2.
b2 :- not r2, not g2.
r3 :- not g3, not b3.
g3 :- not r3, not b3.
b3 :- not r3, not g3.
r4 :- not g4, not b4.
g4 :- not r4, not b4.
b4 :- not r4, not g4.
r5 :- not g5, not b5.
g5 :- not r5, not b5.
b5 :- not r5, not g5.
:- r1, r2.
:- g1, g2.
:- b1, b2.
:- r2, r3.
:- g2, g3.
:- b2, b3.
:- r1, r3.
:- g1, g3.
:- b1, b3.
:- r3, r4.
:- g3, g4.
:- b3, b4.
:- r4, r5.
:- g4, g5.
:- b4, b5.
