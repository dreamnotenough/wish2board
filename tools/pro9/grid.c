/* 双面八方向寻路，接口以 mil 传入。过孔同时避开两面的铜与本网络焊盘。 */
#include <math.h>
#include <stdint.h>
#include <string.h>
#define CAP 1500000
#define INF 0x3f3f3f3f
typedef struct {int p,f,g;} Entry;
static Entry heap[CAP*2];
static unsigned char closed[CAP],occ[CAP],block[CAP],dir[CAP];
static int prev[CAP],cost[CAP],rows,cols,N,size;
static const int dx[]={1,1,0,-1,-1,-1,0,1},dy[]={0,1,1,1,0,-1,-1,-1};
static int before(Entry a,Entry b){return a.f<b.f || (a.f==b.f && a.g>b.g);}
static void push(Entry e){
 int j=++size;
 while(j>1 && before(e,heap[j/2])){heap[j]=heap[j/2];j/=2;}
 heap[j]=e;
}
static Entry pop(void){
 Entry e=heap[1],z=heap[size--]; int j=1;
 while(j*2<=size){
  int c=j*2;
  if(c<size && before(heap[c+1],heap[c]))c++;
  if(!before(heap[c],z))break;
  heap[j]=heap[c];j=c;
 }
 heap[j]=z;return e;
}
static int absolute(int a){return a<0?-a:a;}
static int estimate(int x,int y){x=absolute(x);y=absolute(y);return (x+y)*10-(x<y?x:y)*6;}
static double sq(double v){return v*v;}
#ifdef _WIN32
__declspec(dllexport)
#endif
int route(int w,int h,int step,int sx,int sy,int sz,int tx,int ty,int tz,double width,double *objects,int count,int *out,int cap,int viaCost){
 cols=w/step+1;rows=h/step+1;N=cols*rows;
 if(N*2>=CAP)return -2;
 memset(occ,0,2*N);memset(closed,0,2*N);memset(block,0,N);
 memset(cost,0x3f,2*N*sizeof(int));size=0;
 for(int a=0;a<count;a++){
  double *o=objects+8*a;
  int kind=o[0],mask=o[1],same=o[7];
  double x=o[2],y=o[3],u=o[4],v=o[5],r=o[6],vx=u-x,vy=v-y;
  double len=vx*vx+vy*vy;
  double vdis=r+(kind==2? (same?14:20.5):kind==1?(same?0:19.8):19.6);
  double tdis=r+width/2+6.8;
  if(kind==1 && same)continue;
  if(kind==0 && same)vdis=19.6;
  int x1=(int)((fmin(x,u)-r-33)/step),x2=(int)((fmax(x,u)+r+33)/step);
  int y1=(int)((fmin(y,v)-r-33)/step),y2=(int)((fmax(y,v)+r+33)/step);
  for(int j=y1<0?0:y1;j<=y2 && j<rows;j++)for(int i=x1<0?0:x1;i<=x2 && i<cols;i++){
   int p=i+j*cols;
   double a=i*step,b=j*step,ds;
   if(kind==0)ds=sq(fmax(fmax(x-a,a-u),0))+sq(fmax(fmax(y-b,b-v),0));
   else{
    double s=len?fmin(1,fmax(0,((a-x)*vx+(b-y)*vy)/len)):0;
    ds=sq(a-x-vx*s)+sq(b-y-vy*s);
   }
   if(ds<vdis*vdis)block[p]=1;
   if(!same && ds<tdis*tdis){if(mask&1)occ[p]=1;if(mask&2)occ[p+N]=1;}
  }
 }
 int start=sy*cols+sx+sz*N,end=ty*cols+tx+tz*N;
 if(occ[start]||occ[end])return -1;
 cost[start]=0;dir[start]=9;prev[start]=-1;push((Entry){start,0,0});
 while(size){
  Entry a=pop();int p=a.p;
  if(closed[p])continue;
  closed[p]=1;
  if(p==end){
   int k=0;
   while(p!=-1 && k<cap){out[k++]=p;p=prev[p];}
   return p==-1?k:-3;
  }
  int z=p>=N,y=(p%N)/cols,x=p%cols;
  for(int i=0;i<=8;i++){
   int xx=x,yy=y,zz=z,g=a.g;
   if(i==8){
    if(block[p%N]||x*step<34||y*step<34||x*step>w-34||y*step>h-34)continue;
    zz=1-z;g+=viaCost;
   }else{
    xx+=dx[i];yy+=dy[i];
    if(xx*step<24||yy*step<24||xx*step>w-24||yy*step>h-24)continue;
    g+=(i%2?14:10)+z;
    if(dir[p]<8 && dir[p]!=i)g+=44;
   }
   int q=xx+yy*cols+zz*N;
   if(closed[q]||occ[q]||cost[q]<=g)continue;
   prev[q]=p;cost[q]=g;dir[q]=i;
   if(size>=2*CAP-20)return -4;
   push((Entry){q,g+estimate(xx-tx,yy-ty)+(zz!=tz?viaCost:0),g});
  }
 }
 return 0;
}
