// Study excerpt from q4/v12/layout.hpp, lines 1-85. Requires the research runtime.
#pragma once
#include <cctype>
// Discover flat input records and an output transformation from two confirmed lines.
// Delimiter, widths, labels, output punctuation, field order and values are not supplied.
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
        if(rows.empty()||learned||attempts>=8||text.empty()||text.size()>30000||text.find(char(1))!=string::npos)return;
        auto end=text.rfind('\n');if(end==string::npos||end<=tested)return;
        tested=end;attempts++;
        if(end<=1)return;
        auto mid=text.rfind('\n',end-1);if(mid==string::npos)return;
        auto start=mid?text.rfind('\n',mid-1):string::npos;
        start=start==string::npos?0:start+1;
        string s=text.substr(start,mid-start),t=text.substr(mid+1,end-mid-1);
        for(size_t r=0;r+2<rows.size();r++){
            string v=pattern(s,rows[r]);
            if(v.empty()||v!=pattern(t,rows[r+1]))continue;
            string continuation=text.substr(0,end+1);
            for(size_t k=r+2;k<rows.size()&&continuation.size()<40000;k++){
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
    Guess9 guess(Tokens&hist,int start,int last,int remain,const string&text,const string&fallback){
        int done=int(hist.size())-start;
        if(last>=0&&remain>1&&!rows.empty()){
            advance(text,done);
            if(done<int(proposal.size())){
                if(equal(hist.begin()+start,hist.end(),proposal.begin())){
                    Guess9 g;g.x[0]=hist.back();g.source="layout";g.match=done;
                    g.len=min({2,remain-1,int(proposal.size())-done});
                    copy_n(proposal.data()+done,g.len,g.x+1);return g;
                }
                proposal.clear();
            }
        }
        return plan12(fallback,hist,last,remain);
    }
};
