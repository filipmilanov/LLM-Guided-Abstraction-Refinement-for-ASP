% reachability-06.lp -- reachability (size 6)

on1 :- not off1.
off1 :- not on1.
on2 :- not off2.
off2 :- not on2.
on3 :- not off3.
off3 :- not on3.
on4 :- not off4.
off4 :- not on4.
on5 :- not off5.
off5 :- not on5.
on6 :- not off6.
off6 :- not on6.
n1.
n2 :- n1, on1.
n3 :- n2, on2.
n4 :- n3, on3.
n5 :- n4, on4.
n3 :- n1, on5.
n5 :- n3, on6.
:- not n5.
