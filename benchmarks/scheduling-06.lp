% scheduling-06.lp -- scheduling (size 6)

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
t5s1 :- not t5s2, not t5s3.
t5s2 :- not t5s1, not t5s3.
t5s3 :- not t5s1, not t5s2.
t6s1 :- not t6s2, not t6s3.
t6s2 :- not t6s1, not t6s3.
t6s3 :- not t6s1, not t6s2.
:- t1s1, t2s1.
:- t1s2, t2s2.
:- t1s3, t2s3.
:- t2s1, t3s1.
:- t2s2, t3s2.
:- t2s3, t3s3.
:- t3s1, t4s1.
:- t3s2, t4s2.
:- t3s3, t4s3.
:- t4s1, t5s1.
:- t4s2, t5s2.
:- t4s3, t5s3.
:- t5s1, t6s1.
:- t5s2, t6s2.
:- t5s3, t6s3.
:- t1s2, t6s1.
:- t1s3, t6s1.
:- t1s3, t6s2.
late1 :- t1s3.
late2 :- t2s3.
late3 :- t3s3.
late4 :- t4s3.
late5 :- t5s3.
late6 :- t6s3.
