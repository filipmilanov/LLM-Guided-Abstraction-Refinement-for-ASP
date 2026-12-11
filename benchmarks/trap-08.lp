% trap-08.lp -- trap (size 8)

a1 :- not b1.
b1 :- not a1.
a2 :- not b2.
b2 :- not a2.
a3 :- not b3.
b3 :- not a3.
a4 :- not b4.
b4 :- not a4.
a5 :- not b5.
b5 :- not a5.
a6 :- not b6.
b6 :- not a6.
a7 :- not b7.
b7 :- not a7.
a8 :- not b8.
b8 :- not a8.
bad1 :- a1, not bad1.
bad2 :- a2, not bad2.
bad3 :- a3, not bad3.
bad4 :- a4, not bad4.
c1 :- b1, b2.
c2 :- b2, b3.
c3 :- b3, b4.
c4 :- b4, b5.
c5 :- b5, b6.
c6 :- b6, b7.
c7 :- b7, b8.
