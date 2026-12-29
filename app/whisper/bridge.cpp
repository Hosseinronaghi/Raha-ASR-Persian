#include "whisper.h"
#include <string>
#include <emscripten.h>
static whisper_context* ctx=nullptr;
static std::string result;
extern "C" EMSCRIPTEN_KEEPALIVE int boot(void* bytes, int n) {
    auto init=whisper_context_default_params();
    init.use_gpu=false;
    ctx=whisper_init_from_buffer_with_params(bytes,n,init);
    return ctx!=nullptr;
}
extern "C" EMSCRIPTEN_KEEPALIVE const char* transcribe(float* x,int n,int beam) {
    auto p=whisper_full_default_params(beam>1?WHISPER_SAMPLING_BEAM_SEARCH:WHISPER_SAMPLING_GREEDY);
    p.n_threads=1; p.language="fa"; p.translate=false; p.no_context=true;
    p.print_special=p.print_progress=p.print_realtime=p.print_timestamps=false;
    p.greedy.best_of=1; p.beam_search.beam_size=beam; p.temperature_inc=0;
    p.suppress_blank=true; p.suppress_non_speech_tokens=true;
    if(!ctx || whisper_full(ctx,p,x,n))return nullptr;
    result.clear();
    for(int i=0;i<whisper_full_n_segments(ctx);++i){
        result+=std::to_string(whisper_full_get_segment_t0(ctx,i))+" ";
        result+=std::to_string(whisper_full_get_segment_t1(ctx,i))+" ";
        std::string s=whisper_full_get_segment_text(ctx,i);
        for(char& c:s) if(c=='\n'||c=='\r') c=' ';
        result+=s+"\n";
    }
    return result.c_str();
}
