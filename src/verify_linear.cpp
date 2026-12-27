// Study excerpt from q4/v12/speed12.cpp, lines 59-86. Requires the research runtime.
            if(key!=previous){
                if(!previous.empty())snapshot.release();
                snapshot.capture(key);previous=key;freshkey=true;
            }
            double preparation=seconds(start);
            snapshot.apply(t,feat);double prefill=seconds(start);
            anchors<<c.id<<','<<key.size()<<','<<(freshkey?preparation:0)<<endl;
            while(step<steps){
                int old=llama_perf_context(ctx).n_reused;
                auto a=Clock::now();
                int cap=min(steps-step,256-pos%256);auto g=online?layout.guess(hist,int(t.size()),last,cap,text,var=="format"?"linked":"mix"):plan12(var,hist,last,cap);check(g.len+1<=cap,"crosses KV boundary");double plan=seconds(a);
                int n=1+g.len;
                chunk9(g.x,n);auto all_logits=llama_get_logits(ctx);check(all_logits,"logits");
                int used=0;bool end=false;
                string parts[3];int out[3];
                for(int i=0;i<n;++i){
                    auto p=all_logits+size_t(i)*V;int y=top(p);if(audit)check(p==logits9(i),"logit order");
                    if(!step&&!i)ttft=seconds(start);
                    if(audit)refs.emplace_back(p);
                    out[i]=y;parts[i]=piece(y);hist.push_back(y);used++;
                    if(stop9(y)){stop="eog";end=true;break;}
                    text+=parts[i];auto lf=text.find('\n');
                    if(c.split=="line"&&lf!=string::npos){text.resize(lf);stop="line";end=true;break;}
                    if(i+1<n&&g.x[i+1]!=y)break;
                }
                last=used-1;pos+=used;double rollback=0;
                if(used<n){auto r=Clock::now();rewind9(pos);rollback=seconds(r);}
                check(pos==int(hist.size())-1&&llama_memory_seq_pos_max(mem,0)==pos-1,"unverified cache");
