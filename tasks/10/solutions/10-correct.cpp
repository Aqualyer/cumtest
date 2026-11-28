#include <iostream>
#include <vector>

using namespace std; 

int main(){
    long long n,x0,y0;
    cin >> n >> x0 >> y0;
    vector<long long> x(n),y(n);
    for (int i=0; i<n; ++i){
        cin >> x[i] >> y[i];
    }
    if (n==1){
        if (x[0]==x0 && y[0]==y0){
            cout << "YES\n";
            return 0;
        } else {
            cout << "NO\n";
            return 0;
        }
    }
    for (int i=0; i<n;++i){
        int next=(i+1)%n;
        long long x1=x[i],y1=y[i],x2=x[next],y2=y[next];
        long long a1 = (x2-x1)*(y0-y1)-(x0-x1)*(y2-y1);
        long long a2 = (x1-x0)*(x2-x0)+(y1-y0)*(y2-y0);
        if (a1==0 && a2<=0){
            cout << "YES\n";
            return 0;
        }
    }
    int c=0;
    for (int i=0; i<n;++i){
        int next=(i+1)%n;
        long long x1=x[i],y1=y[i],x2=x[next],y2=y[next];
        if ((y1 > y0) != (y2>y0)){
            long long a1 = (x2-x1)*(y0-y1)-(x0-x1)*(y2-y1);
            if (y1 < y2 && a1>0){
                c++;
            } else if (y1> y2 && a1<0){
                c++;
            }
        }
    }
    if (c%2==0){
        cout << "NO\n";
        return 0;
    } else {
        cout << "YES\n";
        return 0;
    }
}