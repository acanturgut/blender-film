#include <math.h>
#include <stddef.h>
// Direct form II transposed with double precision state.
void filter(float *x, long n, double *c) {
    double z1=0,z2=0;
    for(long i=0;i<n;++i) {
        double a=x[i], b=z1+c[0]*a;
        z1=z2+c[1]*a-c[3]*b;
        z2=c[2]*a-c[4]*b;
        x[i]=b;
    }
}
// Linked stereo peak control with a smooth gain curve and a fixed preview.
void limit(float *st, long n, double target) {
    const int look=112;
    double g=1;
    double release=exp(-1./(48000.*.052));
    for(long i=0;i<n;i++) {
        g=1-(1-g)*release;
        for(int j=0;j<=look && i+j<n;j+=1) {
            double p=fmax(fabs(st[2*(i+j)]),fabs(st[2*(i+j)+1]));
            if(p*g>target) {
                double newg=target/p;
                g=fmin(g,newg+(1-newg)*j/((double)look));
            }
        }
        st[2*i]*=g;st[2*i+1]*=g;
    }
}
