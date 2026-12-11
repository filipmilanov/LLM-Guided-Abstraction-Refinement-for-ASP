% reachability-10.lp -- reachability (size 10)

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
on7 :- not off7.
off7 :- not on7.
on8 :- not off8.
off8 :- not on8.
on9 :- not off9.
off9 :- not on9.
on10 :- not off10.
off10 :- not on10.
n1.
n2 :- n1, on1.
n3 :- n2, on2.
n4 :- n3, on3.
n5 :- n4, on4.
n6 :- n5, on5.
n7 :- n6, on6.
n8 :- n7, on7.
n3 :- n1, on8.
n5 :- n3, on9.
n7 :- n5, on10.
:- not n8.
