% scheduling-04.lp -- scheduling (size 4)

t1s1 :- not t1s2, not t1s3.
t1s2 :- not t1s1, not t1s3.
t1s3 :- not t1s1, not t1s2.
t2s1 :- not t2s2, not t2s3.
t2s2 :- not t2s1, not t2s3.
t2s3 :- not t2s1, not t2s2.
t3s1 :- not t3s2, not t3s3.
t3s2 :- not t3s1, not t3s3.
t3s3 :- not t3s1, not t3s2.
t4s1 :- not t4s2, not t4s3.
t4s2 :- not t4s1, not t4s3.
t4s3 :- not t4s1, not t4s2.
:- t1s1, t2s1.
:- t1s2, t2s2.
:- t1s3, t2s3.
:- t2s1, t3s1.
:- t2s2, t3s2.
:- t2s3, t3s3.
:- t3s1, t4s1.
:- t3s2, t4s2.
:- t3s3, t4s3.
:- t1s2, t4s1.
:- t1s3, t4s1.
:- t1s3, t4s2.
late1 :- t1s3.
late2 :- t2s3.
late3 :- t3s3.
late4 :- t4s3.
