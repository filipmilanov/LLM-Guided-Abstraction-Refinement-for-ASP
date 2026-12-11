% coloring-10.lp -- coloring (size 10)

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
r6 :- not g6, not b6.
g6 :- not r6, not b6.
b6 :- not r6, not g6.
r7 :- not g7, not b7.
g7 :- not r7, not b7.
b7 :- not r7, not g7.
r8 :- not g8, not b8.
g8 :- not r8, not b8.
b8 :- not r8, not g8.
r9 :- not g9, not b9.
g9 :- not r9, not b9.
b9 :- not r9, not g9.
r10 :- not g10, not b10.
g10 :- not r10, not b10.
b10 :- not r10, not g10.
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
:- r5, r6.
:- g5, g6.
:- b5, b6.
:- r6, r7.
:- g6, g7.
:- b6, b7.
:- r7, r8.
:- g7, g8.
:- b7, b8.
:- r8, r9.
:- g8, g9.
:- b8, b9.
:- r9, r10.
:- g9, g10.
:- b9, b10.
