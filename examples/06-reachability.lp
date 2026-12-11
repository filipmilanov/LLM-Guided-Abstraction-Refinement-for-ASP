% Edge selection over 5 edges plus reachability from node 1, requiring node 4 reachable: 15 answer sets.
on1 :- not off1.   off1 :- not on1.
on2 :- not off2.   off2 :- not on2.
on3 :- not off3.   off3 :- not on3.
on4 :- not off4.   off4 :- not on4.
on5 :- not off5.   off5 :- not on5.

n1.
n2 :- n1, on1.
n3 :- n2, on2.
n3 :- n1, on3.
n4 :- n3, on4.
n4 :- n2, on5.

:- not n4.
