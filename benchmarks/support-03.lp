% support-03.lp -- support (size 3)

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
:- a1, a2.
:- a2, a3.
