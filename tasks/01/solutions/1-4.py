K1,M,K2,P2,N2 = map(int,input().split())
A = set()
B = set()
if K1 == K2:
    print(P2,N2)
else:
    for x in range(1,max(K1,K2)+10000):
        P2_x = K2//(M*x) + int(bool(K2%(x*M)))
        K2_x = (K2 - ((P2_x-1)*M*x+1))//x + 1
       
        if P2 == P2_x and N2 == K2_x:
            
            P1 = K1 //(M*x) + int(bool(K1%(M*x)))
            N1 = (K1 - ((P1-1)*M*x + 1))//x + 1
            
          
            B.add(N1)
            A.add(P1)
            
    A = list(A)
    B = list(B)
    
    if len(A) == len(B) == 0:
        print(-1,-1)
    elif len(A) == 1 and len(B) > 1:
        print(A[0], 0)
    elif len(A) > 1 and len(B) == 1:
        print(0, B[0])
    elif len(A) == len(B) == 1:
        print(A[0],B[0])
    elif len(A) > 1 and len(B) > 1:
        print(0, 0)