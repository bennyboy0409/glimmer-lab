// Study excerpt. Requires llama.cpp, Tokens, tokenize, the model context and verification helpers.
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
            proposal=move(p);learned=completed;return;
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
            if(head&&off>=0&&group.size()==1&&left>0){
                auto h=llama_get_embeddings_ith(ctx,off);check(h,"hidden state");
                net.predict(h,tokens.back());float pa=0,pb=0;int x=net.classify(net.out,net.temp,pa);
                if(pa>=net.threshold){group.push_back(x);if(left>=2){int y=net.next(x,pb);if(pa*pb>=net.minimum)group.push_back(y);}}
            }
            plan+=elapsed(a);
            int n=int(group.size());proposed+=n-1;
            decode(group.data(),n,true);calls++;
            if(guard&&n>1){
                bool uncertain=false;
                for(int j=0;j<n;j++){
                    auto p=llama_get_logits_ith(ctx,j);int y=best(j);
                    float second=-1e30f;
                    for(int i=0;i<V;i++)if(i!=y)second=max(second,p[i]);
                    if(p[y]-second<.25f)uncertain=true;
                    if(j+1<n&&group[j+1]!=y)break;
                }
                if(uncertain){
                    check(llama_memory_seq_rm(mem,0,pos,-1),"retry rollback");
                    n=1;decode(group.data(),1,true);retries++;
                }
            }
            int used=0;
            for(int j=0;j<n;j++){
                int y=best(j);add(y);used++;
                if(eos||j+1==n||group[j+1]!=y)break;
            }
            accepted+=used-1;pos+=used;off=used-1;
            if(used<n)check(llama_memory_seq_rm(mem,0,pos,-1),"rollback");
            check(llama_memory_seq_pos_max(mem,0)==pos-1,"cache prefix");
        }
