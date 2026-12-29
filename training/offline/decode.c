/* Raha-ASR-Persian, GPL-3.0-or-later. Windows Media Foundation to f32 mono 16k. */
#define COBJMACROS
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <stdio.h>
#include <io.h>
#include <fcntl.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#define TRY(call) do{ hr=(call); if(FAILED(hr)){fprintf(stderr,"Media Foundation error 0x%08lx at %d\n",(unsigned long)hr,__LINE__); goto done;} }while(0)
#define SET(k,n) TRY(IMFMediaType_SetUINT32(t,&k,n))
int wmain(int argc,wchar_t **argv){
    HRESULT hr=E_FAIL; IMFSourceReader *r=NULL; IMFMediaType *t=NULL; IMFSample *s=NULL; IMFMediaBuffer *buf=NULL;
    DWORD a=MF_SOURCE_READER_FIRST_AUDIO_STREAM, flags,n; BYTE *ptr; int started=0;
    if(argc!=2 || FAILED(CoInitializeEx(NULL,COINIT_MULTITHREADED)))return 1;
    _setmode(_fileno(stdout),_O_BINARY);
    TRY(MFStartup(MF_VERSION,MFSTARTUP_FULL));started=1;
    TRY(MFCreateSourceReaderFromURL(argv[1],NULL,&r));
    TRY(IMFSourceReader_SetStreamSelection(r,MF_SOURCE_READER_ALL_STREAMS,FALSE));
    TRY(IMFSourceReader_SetStreamSelection(r,a,TRUE));
    TRY(MFCreateMediaType(&t));
    TRY(IMFMediaType_SetGUID(t,&MF_MT_MAJOR_TYPE,&MFMediaType_Audio));
    TRY(IMFMediaType_SetGUID(t,&MF_MT_SUBTYPE,&MFAudioFormat_Float));
    SET(MF_MT_AUDIO_NUM_CHANNELS,1); SET(MF_MT_AUDIO_SAMPLES_PER_SECOND,16000);
    SET(MF_MT_AUDIO_BITS_PER_SAMPLE,32); SET(MF_MT_AUDIO_BLOCK_ALIGNMENT,4);
    SET(MF_MT_AUDIO_AVG_BYTES_PER_SECOND,64000); SET(MF_MT_ALL_SAMPLES_INDEPENDENT,TRUE);
    TRY(IMFSourceReader_SetCurrentMediaType(r,a,NULL,t));
    for(;;){
        TRY(IMFSourceReader_ReadSample(r,a,0,NULL,&flags,NULL,&s));
        if(flags & (MF_SOURCE_READERF_ERROR|MF_SOURCE_READERF_CURRENTMEDIATYPECHANGED)){hr=E_FAIL;goto done;}
        if(s){
            TRY(IMFSample_ConvertToContiguousBuffer(s,&buf));
            TRY(IMFMediaBuffer_Lock(buf,&ptr,NULL,&n));
            int ok=(fwrite(ptr,1,n,stdout)==n);
            IMFMediaBuffer_Unlock(buf); IMFMediaBuffer_Release(buf); buf=NULL;
            IMFSample_Release(s);s=NULL;
            if(!ok){hr=E_FAIL;goto done;}
        }
        if(flags&MF_SOURCE_READERF_ENDOFSTREAM)break;
    }
done:
    if(buf) IMFMediaBuffer_Release(buf);
    if(s) IMFSample_Release(s);
    if(t) IMFMediaType_Release(t);
    if(r) IMFSourceReader_Release(r);
    if(started) MFShutdown();
    CoUninitialize();
    return FAILED(hr)?1:0;
}
