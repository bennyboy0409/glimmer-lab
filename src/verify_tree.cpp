// Study excerpt from q4/v20/cond22.cpp, lines 160-193. Requires the research runtime.
                auto all_logits=llama_get_logits(ctx);check(all_logits,"logits");
                int used=0;bool end=false;
                string parts[3];int out[3],rows[3]={0,-1,-1};
                int row=0;
                for(;;){
                    check(used<3&&row<n,"bad path");
                    auto p=all_logits+size_t(row)*V;int y=top(p);
                    if(audit)check(p==logits9(row),"logit order");
                    if(!step&&!used)ttft=seconds(start);
                    if(audit)refs.emplace_back(p);
                    rows[used]=row;out[used]=y;parts[used]=piece(y);hist.push_back(y);used++;
                    if(stop9(y)){stop="eog";end=true;break;}
                    text+=parts[used-1];auto lf=text.find('\n');
                    if(c.split=="line"&&lf!=string::npos){text.resize(lf);stop="line";end=true;break;}
                    if(fork15){
                        if(row==0){
                            if(y==ids[1])row=1;
                            else if(y==ids[2])row=2;
                            else break;
                        }else if(row<=2&&n==5&&y==ids[row+2])row+=2;
                        else break;
                    }else if(row+1<n&&ids[row+1]==y)row++;
                    else break;
                }
                double save_us=0;
                if(draft.use_memory){
                    auto save=Clock::now();
                    for(int i=0;i<used;i++)draft.add(hidden9(rows[i]),out[i]);
                    check(int(draft.tokens.size())==step+used,"position drift");
                    save_us=seconds(save)*1e6;
                }
                last=rows[used-1];pos+=used;double rollback=0;
                if(used<n){auto r=Clock::now();if(fork15)tree_commit(pos-used,used,rows[1]);else rewind9(pos);rollback=seconds(r);}
                check(pos==int(hist.size())-1&&llama_memory_seq_pos_max(mem,0)==pos-1,"unverified cache");
