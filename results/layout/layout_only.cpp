// Standalone extraction after the benchmark. Inactive neural and guard branches removed.
#include "llama.h"
#include <algorithm>
#include <chrono>
#include <iostream>
#include <iomanip>
#include <fstream>
#include <sstream>
#include <vector>
#include <stdexcept>
#include <cmath>
#include <cctype>
using namespace std;
using Row=vector<float>;using Tokens=vector<int>;
constexpr int V=202048,H=6656;
void check(bool x,const string& msg){if(!x)throw runtime_error(msg);}
const llama_vocab* vocab;
Tokens tokenize(const string&s,bool special){
    Tokens t(s.size()+64);int n=llama_tokenize(vocab,s.data(),int(s.size()),t.data(),int(t.size()),false,special);
    check(n>=0,"tokenize");t.resize(n);return t;
}
struct Layout12 {
    vector<vector<string>> rows;
    Tokens proposal;
    size_t tested=0;
    int attempts=0,learned=0;
    static string trim(string v){
        auto start=v.find_first_not_of(" \t\r");
        return start==string::npos?"":v.substr(start,v.find_last_not_of(" \t\r")-start+1);
    }
    void parse(const string& raw){
        const string user="<|start|>user<|message|>";
        auto a=raw.find(user);if(a==string::npos)return;
        a+=user.size();auto stop=raw.find("<|eot|>",a);
        for(char sep:{'\t',';','|',','}){
            istringstream doc(raw.substr(a,stop-a));string line;vector<vector<string>> run;
            while(getline(doc,line)){
                vector<string> values;istringstream input(line);
                for(string x;getline(input,x,sep);)if(!trim(x).empty())values.push_back(trim(x));
                if(values.size()<2||values.size()>24){run.clear();continue;}
                if(!run.empty()&&run.back().size()!=values.size())run.clear();
                run.push_back(values);if(run.size()>rows.size())rows=run;
            }
        }
        if(rows.size()<4)rows.clear();
    }
    static bool word(char c){return isalnum((unsigned char)c)!=0||c=='_';}
    static string pattern(const string&s,const vector<string>&row){
        string out;int hits=0;
        for(size_t j=0;j<s.size();){
            size_t best=0;int slot=-1;
            if(j==0||!word(s[j-1]))for(int k=0;k<int(row.size());k++){
                size_t len=row[k].size();
                if(len>best&&j+len<=s.size()&&s.compare(j,len,row[k])==0&&
                   (j+len==s.size()||!word(s[j+len]))){best=len;slot=k;}
            }
            if(slot<0)out+=s[j++];
            else{out+=char(1);out+=char(slot+32);hits++;j+=best;}
        }
        return hits>=2?out:"";
    }
    void advance(const string& text,int completed){
        if(rows.empty()||learned||attempts>=128||text.empty()||text.size()>30000||text.find(char(1))!=string::npos)return;
        auto end=text.rfind('\n');if(end==string::npos||end<=tested)return;
        tested=end;attempts++;
        if(end<=1)return;
        auto mid=text.rfind('\n',end-1);if(mid==string::npos)return;
        auto start=mid?text.rfind('\n',mid-1):string::npos;
        start=start==string::npos?0:start+1;
        string s=text.substr(start,mid-start),t=text.substr(mid+1,end-mid-1);
        for(int dir : {1,-1})for(int r=0;r<int(rows.size());++r){
            if(r+2*dir<0||r+2*dir>=int(rows.size()))continue;
            string v=pattern(s,rows[r]);
            if(v.empty()||v!=pattern(t,rows[r+dir]))continue;
            string continuation=text.substr(0,end+1);
            for(int k=r+2*dir;k>=0&&k<int(rows.size())&&continuation.size()<40000;k+=dir){
                for(size_t j=0;j<v.size();j++){
                    if(v[j]!=char(1))continuation+=v[j];
                    else continuation+=rows[k].at((unsigned char)v[++j]-32);
                }
                continuation+='\n';
            }
            if(continuation.compare(0,text.size(),text)!=0)continue;
            auto p=tokenize(continuation,false);if(int(p.size())<=completed)continue;
            proposal=std::move(p);learned=completed;return;
        }
    }
};

// Bootstrap a long candidate only if the first complete line binds each field once.
static void early(Layout12& l,const string& text,int done){
    if(l.learned||l.rows.empty()||text.empty()||text.back()!='\n'||text.find('\n')!=text.size()-1||text.find(char(1))!=string::npos)return;
    const auto& row=l.rows.front();
    if(row.size()<3)return;
    for(auto& val:row)if(count(row.begin(),row.end(),val)!=1)return;
    auto pat=Layout12::pattern(text,row);if(pat.empty())return;
    vector<int> counts(row.size());
    for(size_t j=0;j<pat.size();j++)if(pat[j]==1)counts.at((unsigned char)pat.at(++j)-32)++;
    if(count(counts.begin(),counts.end(),1)!=int(row.size()))return;
    string s=text;
    for(size_t i=1;i<l.rows.size()&&s.size()<40000;i++)
        for(size_t j=0;j<pat.size();j++){
            if(pat[j]==1)s+=l.rows[i].at((unsigned char)pat.at(++j)-32);
            else s+=pat[j];
        }
    l.proposal=tokenize(s,false);l.learned=done;
}
using Clock=chrono::steady_clock;
double elapsed(Clock::time_point t){return chrono::duration<double>(Clock::now()-t).count();}
int main(int argc,char**argv)try{
    check(argc==4,"usage: model schedule outdir");

    llama_backend_init();
    auto mp=llama_model_default_params();mp.n_gpu_layers=99;mp.load_mode=LLAMA_LOAD_MODE_DIRECT_IO;
    mp.progress_callback=[](float frac,void*)->bool{
        static int percent=-1;int done=int(100*frac);
        if(done!=percent){cerr<<"loading "<<done<<"%"<<endl;percent=done;}
        return isfinite(frac);
    };
    auto dev=ggml_backend_dev_by_name("Vulkan0");check(dev,"no Vulkan0");
    llama_model_tensor_buft_override overrides[]={{"token_embd.weight",ggml_backend_dev_buffer_type(dev)},{nullptr,nullptr}};
    mp.tensor_buft_overrides=overrides;
    auto model=llama_model_load_from_file(argv[1],mp);check(model,"load");
    vocab=llama_model_get_vocab(model);check(llama_vocab_n_tokens(vocab)==V&&llama_model_n_embd_out(model)==H,"shape");
    auto cp=llama_context_default_params();cp.n_ctx=8192;cp.n_batch=256;cp.n_ubatch=256;cp.n_seq_max=1;cp.n_threads=cp.n_threads_batch=12;
    cp.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_ENABLED;
    auto ctx=llama_init_from_model(model,cp);check(ctx,"context");
    auto mem=llama_get_memory(ctx);
    auto decode=[&](int*x,int n,bool all){
        auto batch=llama_batch_get_one(x,n);
        int8_t mask[256];fill_n(mask,n,1);
        if(all)batch.logits=mask;
        check(llama_decode(ctx,batch)==0,"decode failed");
    };
    auto best=[&](int i){auto p=llama_get_logits_ith(ctx,i);check(p,"logits");return int(max_element(p,p+V)-p);};
    string dir=argv[3],key,mode,id;int limit,width;
    ifstream schedule(argv[2]);check(bool(schedule),"schedule");
    bool warm=false;
    while(schedule>>key>>id>>mode>>limit>>width){
        check(width>=0&&width<256&&limit>0,"limits");
        check(key.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")==string::npos,"key");
        check(id.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")==string::npos,"id");
        ifstream file(dir+"/../"+id+".in",ios::binary);
        string line;getline(file,line);istringstream input(line);
        Tokens prompt;int t;while(input>>t)prompt.push_back(t);
        string raw((istreambuf_iterator<char>(file)),{});check(prompt.size()>=24&&prompt.size()+limit<8192&&tokenize(raw,true)==prompt,"prompt mismatch");
        if(!warm){decode(prompt.data(),24,false);int w=best(-1);for(int i=1;i<5;i++){decode(&w,1,false);w=best(-1);}warm=true;}
        llama_memory_clear(mem,true);llama_set_embeddings(ctx,false);
        bool structured=mode=="layout"||mode=="early";
        check(structured||mode=="base","invalid mode");
        check(!ifstream(dir+"/"+key+".out")&&!ifstream(dir+"/"+key+".txt")&&!ifstream(dir+"/"+key+".extra"),"existing record");
        cout<<"starting "<<key<<endl;
        auto start=Clock::now();Layout12 layout;
        if(structured)layout.parse(raw);
        Tokens tokens;string text;int pos=int(prompt.size());
        for(int i=0;i<pos;i+=256)decode(prompt.data()+i,min(256,pos-i),false);
        int last=best(-1);double ttft=elapsed(start);
        int retries=0,stopid=-1;bool eos=false;int calls=0,proposed=0,accepted=0,usedLayout=0,off=-1;double plan=0;
        auto add=[&](int x){
            if(llama_vocab_is_eog(vocab,x)){eos=true;stopid=x;return;}
            char buf[2048];int n=llama_token_to_piece(vocab,x,buf,sizeof(buf),0,false);
            check(n>=0,"piece");text.append(buf,n);tokens.push_back(x);
        };
        add(last);
        while(!eos&&int(tokens.size())<limit){
            auto a=Clock::now();
            int left=min(width,limit-int(tokens.size())-1);
            Tokens group{tokens.back()};
            if(!layout.rows.empty()&&left>0){
                int done=int(tokens.size());if(mode=="early")early(layout,text,done);layout.advance(text,done);
                auto& p=layout.proposal;
                if(done<int(p.size())&&equal(tokens.begin(),tokens.end(),p.begin())){
                    int count=min(left,int(p.size())-done);
                    group.insert(group.end(),p.begin()+done,p.begin()+done+count);usedLayout+=count;
                }else if(!p.empty()){p.clear();layout.learned=0;}
            }
            plan+=elapsed(a);
            int n=int(group.size());proposed+=n-1;
            decode(group.data(),n,true);calls++;
            int used=0;
            for(int j=0;j<n;j++){
                int y=best(j);add(y);used++;
                if(eos||j+1==n||group[j+1]!=y)break;
            }
            accepted+=used-1;pos+=used;off=used-1;
            if(used<n)check(llama_memory_seq_rm(mem,0,pos,-1),"rollback");
            check(llama_memory_seq_pos_max(mem,0)==pos-1,"cache prefix");
        }
        double wall=elapsed(start);
        string base=dir+"/"+key;
        ofstream extra(base+".extra");extra<<stopid<<" "<<retries<<endl;
        ofstream bytes(base+".txt",ios::binary);bytes<<text;bytes.close();
        ofstream f(base+".out");f<<setprecision(15)<<ttft<<" "<<wall<<" "<<plan<<" "<<calls<<" "<<proposed<<" "<<accepted<<" "<<usedLayout<<" "<<(eos?"eos":"limit")<<"\n";
        for(int x:tokens)f<<x<<" ";f<<endl;check(bool(f)&&bool(bytes),"write");
        cout<<key<<" "<<tokens.size()<<" "<<wall<<" s "<<(tokens.size()-1)/(wall-ttft)<<" visible/s accepted "<<accepted<<"/"<<proposed<<" layout "<<usedLayout<<endl;
    }
    llama_free(ctx);llama_model_free(model);llama_backend_free();
}catch(const exception&e){cerr<<e.what()<<endl;return 1;}
