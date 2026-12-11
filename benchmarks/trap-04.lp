% trap-04.lp -- trap (size 4)

a1 :- not b1.
b1 :- not a1.
a2 :- not b2.
b2 :- not a2.
a3 :- not b3.
b3 :- not a3.
a4 :- not b4.
b4 :- not a4.
bad1 :- a1, not bad1.
bad2 :- a2, not bad2.
c1 :- b1, b2.
c2 :- b2, b3.
c3 :- b3, b4.
