// Study excerpt from q4/v20/q22.hpp, lines 77-100. Requires the research runtime.
    void run(int tok){
        const int now=code.at(tok);
        // Match V22's normalized byte grid before applying the existing Q8 linear layers.
        for(float& f:x)f=nearbyintf(f*21.f)/21.f;
        if(cur22.empty())proj.apply(x,b,z,E.data()+now*w,testing);
        else{
            proj.apply(x,b,z,nullptr,testing);
            int before=previous<0?k+1:code.at(previous);
            for(int i=0;i<w;i++){
                float gate=cur22[now*w+i]+(prev22.empty()?0.f:prev22[before*w+i]);
                z[i]=max(0.f,z[i]*(1.f+tanhf(gate))+E[now*w+i]);
            }
        }
        mainOut.apply(z,a,out,nullptr,testing);
    }
    void predict(float *state,int tok){
        for(int i=0;i<H;i++)x[i]=clamp((state[i]-mu[i])/sd[i],-6.f,6.f);
        run(tok);
    }
    int next(int tok,float &conf){
        nextLayer.apply(z,D,q,F.data()+code.at(tok)*w,testing);
        nextOut.apply(q,B,out2,nullptr,testing);
        return classify(out2,temp2,conf);
    }
