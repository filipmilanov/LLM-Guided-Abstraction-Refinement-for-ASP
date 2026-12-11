% support-06.lp -- support (size 6)

g1 :- not ng1.
ng1 :- not g1.
a1 :- g1.
a1 :- b1.
b1 :- a1.
g2 :- not ng2.
ng2 :- not g2.
a2 :- g2.
a2 :- b2.
b2 :- a2.
g3 :- not ng3.
ng3 :- not g3.
a3 :- g3.
a3 :- b3.
b3 :- a3.
g4 :- not ng4.
ng4 :- not g4.
a4 :- g4.
a4 :- b4.
b4 :- a4.
g5 :- not ng5.
ng5 :- not g5.
a5 :- g5.
a5 :- b5.
b5 :- a5.
g6 :- not ng6.
ng6 :- not g6.
a6 :- g6.
a6 :- b6.
b6 :- a6.
:- a1, a2.
:- a2, a3.
:- a3, a4.
:- a4, a5.
:- a5, a6.
