'use client'

import { useState, useRef, useEffect, memo } from 'react';
import { StopCircle, Mic, Send, Paperclip, Square } from 'lucide-react';
import { useSentioAsrStore, useChatRecordStore } from '~/lib/store/sentio';
import { CHAT_ROLE } from '~/lib/protocol';
import { api_asr_infer_file } from '~/lib/api/server';
import { createASRWebsocketClient, WS_RECV_ACTION_TYPE, WS_SEND_ACTION_TYPE } from '~/lib/api/websocket';
import { convertToMp3, convertFloat32ArrayToMp3, AudioRecoder } from '~/lib/utils/audio';
import Recorder from 'js-audio-recorder';
import { useMicVAD } from "@ricky0123/vad-react"
import { useChatWithAgent, useAudioTimer } from '../../hooks/chat';
import { getSrcPath } from '~/lib/path';
import clsx from 'clsx';

let micRecoder: Recorder | null = null;

export const ChatInput = memo(({ 
    postProcess
}: {
    postProcess?: (conversation_id: string, message_id: string, think: string, content: string) => void
   
}) => {
    const [message, setMessage] = useState("");
    const [startMicRecord, setStartMicRecord] = useState(false);
    const [startAsrConvert, setStartAsrConvert] = useState(false);
    const { enable: enableASR, engine: asrEngine, settings: asrSettings } = useSentioAsrStore();
    const { chat, abort, chatting } = useChatWithAgent();
    const { startAudioTimer, stopAudioTimer } = useAudioTimer();
    const handleStartRecord = () => {
        abort();
        if (micRecoder == null) {
            micRecoder = new Recorder({
                sampleBits: 16,
                sampleRate: 16000,
                numChannels: 1,
                compiling: false,
            })
        }
        micRecoder.start().then(
            () => {
                startAudioTimer();
                setStartMicRecord(true);
            }, () => {
                alert("Microphone access failed");
            }
        )
    }

    const handleStopRecord = async () => {
        if (!micRecoder) return;
        micRecoder.stop();
        setStartMicRecord(false);
        if (!stopAudioTimer()) return;
        // 开始做语音识别
        setMessage("Converting speech...");
        setStartAsrConvert(true);
        // 获取mp3数据, 转mp3的计算放到web客户端, 后端拿到的是mp3数据
        const mp3Blob = convertToMp3(micRecoder);
        let asrResult = "";
        try {
            asrResult = await api_asr_infer_file(asrEngine, asrSettings, mp3Blob);
            if (asrResult.length > 0) {
                setMessage(asrResult);
            } else {
                setMessage("");
            }
        } catch (e) {
            console.error(e);
            setMessage("Conversion failed");
        }
        setStartAsrConvert(false);
    }

    const onFileClick = () => {
        // TODO: open file dialog
    }
    const onSendClick = () => {
        if (message == "") return;
        chat(message, postProcess);
        setMessage("");
    }
    const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
        if (e.key === "Enter") {
            onSendClick();
        }
    }
    // 快捷键
    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            if (e.key === "m" && e.ctrlKey) {
                if (startMicRecord) {
                    handleStopRecord();
                } else {
                    handleStartRecord();
                }
            }
        }
        window.addEventListener("keydown", handleKeyDown);
        return () => {
            window.removeEventListener("keydown", handleKeyDown);
        }
    })

    return (
        <div className='flex flex-col w-full items-center z-10 gap-2'>
            <div className='relative flex w-full items-center z-10 bg-white rounded-xl px-3 py-2.5 border-2 border-gray-200 shadow-md gap-2 transition-all duration-300 hover:shadow-xl hover:scale-105 hover:border-blue-400 focus-within:shadow-xl focus-within:scale-105 focus-within:border-blue-500 group'>
                {/* 装饰线条 - 左上角 */}
                <div className="absolute -top-1 -left-1 w-4 h-4 border-t-2 border-l-2 border-blue-400 rounded-tl-lg opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-300"></div>
                {/* 装饰线条 - 右上角 */}
                <div className="absolute -top-1 -right-1 w-4 h-4 border-t-2 border-r-2 border-blue-400 rounded-tr-lg opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-300"></div>
                {/* 装饰线条 - 左下角 */}
                <div className="absolute -bottom-1 -left-1 w-4 h-4 border-b-2 border-l-2 border-blue-400 rounded-bl-lg opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-300"></div>
                {/* 装饰线条 - 右下角 */}
                <div className="absolute -bottom-1 -right-1 w-4 h-4 border-b-2 border-r-2 border-blue-400 rounded-br-lg opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-300"></div>

                {/* 发光效果 */}
                <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-blue-400/0 via-blue-400/5 to-purple-400/0 opacity-0 group-hover:opacity-100 group-focus-within:opacity-100 transition-opacity duration-300 pointer-events-none"></div>
                <button
                    type="button"
                    disabled={!enableASR}
                    aria-label="toggle microphone"
                    className={clsx(
                        "relative z-10 focus:outline-none p-1.5 rounded-lg transition-all",
                        startMicRecord ? "text-red-500 bg-red-100 animate-pulse" : enableASR ? "text-gray-600 hover:text-blue-500 hover:bg-blue-50" : "text-gray-300 cursor-not-allowed"
                    )}
                    onClick={startMicRecord ? handleStopRecord : handleStartRecord}
                >
                    {startMicRecord ? (
                        <StopCircle className='w-5 h-5' />
                    ) : (
                        startAsrConvert ? (
                            <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-gray-900"></div>
                        ) : (
                            <Mic className='w-5 h-5' />
                        )
                    )}
                </button>

                <input
                    className='relative z-10 flex-1 bg-transparent border-none outline-none text-gray-800 placeholder-gray-400 text-sm'
                    type='text'
                    placeholder={startMicRecord ? "Listening..." : "Type a message..."}
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    onKeyDown={onKeyDown}
                    disabled={startMicRecord || startAsrConvert}
                />

                {chatting ? (
                    <button
                        type="button"
                        onClick={abort}
                        className="relative z-10 focus:outline-none text-gray-500 hover:text-red-500 p-1 transition-colors"
                    >
                        <StopCircle className='w-5 h-5' />
                    </button>
                ) : null}

                <button
                    className='relative z-10 text-blue-500 hover:text-blue-600 p-1 disabled:opacity-50 transition-all hover:scale-110'
                    onClick={onSendClick}
                    disabled={!message.trim()}
                >
                    <Send className='w-5 h-5' />
                </button>
            </div>
        </div>
    )
});

const convertFloat32ToAnalyseData = (float32Data: Float32Array) => {
    const analyseData = new Uint8Array(float32Data.length);
    const dataLength = float32Data.length;

    for (let i = 0; i < dataLength; i++) {
        const value = float32Data[i];
        // 将 -1 到 1 的值映射到 0 到 255
        const mappedValue = Math.round((value + 1) * 128);
        // 确保值在 0 到 255 之间
        analyseData[i] = Math.max(0, Math.min(255, mappedValue));
    }

    return analyseData;
}

export const ChatVadInput = memo(() => {
    const canvasRef = useRef<HTMLCanvasElement | null>(null)
    const ctxRef = useRef<CanvasRenderingContext2D | null>(null)
    const { engine: asrEngine, settings: asrSettings } = useSentioAsrStore();
    const { chat, abort, chatting } = useChatWithAgent();
    const { startAudioTimer, stopAudioTimer } = useAudioTimer();
    const waveData = useRef<Uint8Array | null>();
    const drawId = useRef<number | null>(null);

    const handleSpeechEnd = async (audio: Float32Array) => {
        // 获取mp3数据, 转mp3的计算放到web客户端, 后端拿到的是mp3数据
        const mp3Blob = convertFloat32ArrayToMp3(audio);
        let asrResult = ""
        try {
            asrResult = await api_asr_infer_file(asrEngine, asrSettings, mp3Blob);
            if (asrResult && asrResult.length > 0) {
                chat(asrResult);
            }
        } catch (e) {
            console.error(e);
        }
    }
    const chattingRef = useRef(chatting);

    useEffect(() => {
        chattingRef.current = chatting;
    }, [chatting]);

    const vad = useMicVAD({
        baseAssetPath: getSrcPath("vad/"),
        onnxWASMBasePath: getSrcPath("vad/"),
        // model: "v5",
        onSpeechStart: () => {
            // 使用 ref 确保获取最新的 chatting 状态
            if (chattingRef.current) return;
            abort();
            startAudioTimer();
        },
        onFrameProcessed: (audio, frame) => {
            // 如果正在聊天，不处理音频帧，避免误判
            if (chattingRef.current) return;
            // frame 转 dataUnit8Array
            const dataUnit8Array = convertFloat32ToAnalyseData(frame);
            waveData.current = dataUnit8Array;
        },
        onSpeechEnd: (audio) => {
            // 使用 ref 确保获取最新的 chatting 状态
            if (chattingRef.current) return;
            if (stopAudioTimer()) {
                handleSpeechEnd(audio);
            }
        },
    });

    useEffect(() => {
        if (chatting) {
            // AI 正在说话时，立即暂停 VAD
            vad.pause();
        } else {
            // AI 说完后，延迟 500ms 再启动 VAD，避免捕获到残留声音
            const timer = setTimeout(() => {
                vad.start();
            }, 500);
            return () => clearTimeout(timer);
        }
    }, [chatting, vad])

    const initCanvas = () => {
        const dpr = window.devicePixelRatio || 1
        const canvas = document.getElementById('voice-input') as HTMLCanvasElement

        if (canvas) {
            const { width: cssWidth, height: cssHeight } = canvas.getBoundingClientRect()

            canvas.width = dpr * cssWidth
            canvas.height = dpr * cssHeight
            canvasRef.current = canvas

            const ctx = canvas.getContext('2d')
            if (ctx) {
                ctx.scale(dpr, dpr)
                ctx.fillStyle = 'rgb(215, 183, 237)'
                ctxRef.current = ctx
            }
        }
    }

    function drawCanvas() {
        const canvas = canvasRef.current!
        const ctx = ctxRef.current!
        if (canvas && ctx && waveData.current) {
            const resolution = 3
            const dataArray = [].slice.call(waveData.current)
            const lineLength = parseInt(`${canvas.width / resolution}`)
            const gap = parseInt(`${dataArray.length / lineLength}`)

            ctx.clearRect(0, 0, canvas.width, canvas.height)
            ctx.beginPath()
            let x = 0
            for (let i = 0; i < lineLength; i++) {
                let v = dataArray.slice(i * gap, i * gap + gap).reduce((prev: number, next: number) => {
                    return prev + next
                }, 0) / gap

                const y = (v - 128) / 128 * canvas.height

                ctx.moveTo(x, 16)
                if (ctx.roundRect)
                    ctx.roundRect(x, 16 - y, 2, y, [1, 1, 0, 0])
                else
                    ctx.rect(x, 16 - y, 2, y)
                ctx.fill()
                x += resolution
            }
            ctx.closePath();
        }
        drawId.current = requestAnimationFrame(drawCanvas);
    }

    useEffect(() => {
        initCanvas();
        drawId.current = requestAnimationFrame(drawCanvas);
        return () => {
            !!drawId.current && cancelAnimationFrame(drawId.current);
        }
    }, [])

    return (
        <div className='flex flex-col h-10 w-1/2 md:w-1/3 items-center relative'>
            {chatting && (
                <div className="absolute inset-0 z-20 flex items-center justify-center">
                     <button
                        onClick={abort}
                        className="flex items-center gap-2 px-4 py-1.5 bg-red-500 hover:bg-red-600 hover:scale-105 text-white rounded-full transition-all shadow-md"
                    >
                        <Square className="fill-current" size={14} />
                        <span className="text-sm font-medium">Interrupt</span>
                    </button>
                </div>
            )}
            {vad.loading && <div className='flex flex-row gap-1 items-center'>
                    <p className='text-xl font-bold'>Loading VAD...</p>
                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-gray-900"></div>
                </div>
            }
            <canvas id="voice-input" className={clsx('h-full w-full', chatting && 'opacity-20')} />
        </div>
        
    )
});

export const ChatStreamInput = memo(() => {
    const canvasRef = useRef<HTMLCanvasElement | null>(null)
    const ctxRef = useRef<CanvasRenderingContext2D | null>(null)
    const { chat, abort, chatting } = useChatWithAgent();
    const chattingRef = useRef(chatting);
    const { engine, settings } = useSentioAsrStore();
    const { getLastRecord, updateLastRecord, addChatRecord, deleteLastRecord } = useChatRecordStore();
    const waveData = useRef<Uint8Array | null>();
    const drawId = useRef<number | null>(null);
    const [engineLoading, setEngineLoading] = useState<boolean>(true);
    const engineReady = useRef<boolean>(false);

    useEffect(() => {
        chattingRef.current = chatting;
    }, [chatting]);

    const initCanvas = () => {
        const dpr = window.devicePixelRatio || 1
        const canvas = document.getElementById('voice-input') as HTMLCanvasElement

        if (canvas) {
            const { width: cssWidth, height: cssHeight } = canvas.getBoundingClientRect()

            canvas.width = dpr * cssWidth
            canvas.height = dpr * cssHeight
            canvasRef.current = canvas

            const ctx = canvas.getContext('2d')
            if (ctx) {
                ctx.scale(dpr, dpr)
                ctx.fillStyle = 'rgb(215, 183, 237)'
                ctxRef.current = ctx
            }
        }
    }

    function drawCanvas() {
        const canvas = canvasRef.current!
        const ctx = ctxRef.current!
        if (canvas && ctx && waveData.current) {
            const dataArray = [].slice.call(waveData.current)
            const resolution = 10
            const lineLength = parseInt(`${canvas.width / resolution}`)
            const gap = parseInt(`${dataArray.length / lineLength}`)
            ctx.clearRect(0, 0, canvas.width, canvas.height)
            ctx.beginPath()
            let x = 0
            for (let i = 0; i < lineLength; i++) {
                let v = dataArray.slice(i * gap, i * gap + gap).reduce((prev: number, next: number) => {
                    return prev + next
                }, 0) / gap
                const y = (v - 128) / 128 * canvas.height

                ctx.moveTo(x, 16)
                if (ctx.roundRect)
                    ctx.roundRect(x, 16 - y, 2, y, [1, 1, 0, 0])
                else
                    ctx.rect(x, 16 - y, 2, y)
                ctx.fill()
                x += resolution
            }
            ctx.closePath();
        }
        drawId.current = requestAnimationFrame(drawCanvas);
    }

    useEffect(() => {
        const asrWsClient = createASRWebsocketClient({
            engine: engine,
            config: settings,
            onMessage: (action: string, data: Uint8Array) => {
                const recvAction = action as WS_RECV_ACTION_TYPE;
                const recvData = new TextDecoder('utf-8').decode(data).trim();
                switch (recvAction) {
                    case WS_RECV_ACTION_TYPE.ENGINE_INITIALZING:
                        break;
                    case WS_RECV_ACTION_TYPE.ENGINE_STARTED:
                        setEngineLoading(false);
                        engineReady.current = true;
                        break;
                    case WS_RECV_ACTION_TYPE.ENGINE_PARTIAL_OUTPUT:
                        const lastChatRecord = getLastRecord();
                        if (lastChatRecord && lastChatRecord.role == CHAT_ROLE.AI) {
                            abort();
                            addChatRecord({ role: CHAT_ROLE.HUMAN, think: "", content: recvData })
                        } else {
                            updateLastRecord({ role: CHAT_ROLE.HUMAN, think: "", content: recvData })
                        }
                        break;
                    case WS_RECV_ACTION_TYPE.ENGINE_FINAL_OUTPUT:
                        deleteLastRecord();
                        chat(recvData);
                        break;
                    case WS_RECV_ACTION_TYPE.ENGINE_STOPPED:
                        setEngineLoading(true);
                        engineReady.current = false;
                        break;
                    case WS_RECV_ACTION_TYPE.ERROR:
                        setEngineLoading(true);
                        engineReady.current = false;
                        alert(recvData);
                        break;
                    default:
                        break;
                }
            },
            onError: (error: Error) => {
                alert(error.message);
            }
        })
        const audioRecoder = new AudioRecoder(
            16000, 
            1, 
            16000 / 1000 * 60 * 2, // 60ms数据(字节数, 一个frame 16位, 2个byte)
            (chunk: Uint8Array) => {
                try {
                    // Do not send if chatting
                    if (chattingRef.current) return;
                    if (asrWsClient.isConnected && engineReady.current) {
                        asrWsClient.sendMessage(WS_SEND_ACTION_TYPE.ENGINE_PARTIAL_INPUT, chunk) 
                    }
                } catch(error: any) {
                    console.error(error);
                }
            },
            (chunk: Float32Array) => {
                if (engineReady.current) {
                    waveData.current = convertFloat32ToAnalyseData(chunk);
                }
            }
        );
        initCanvas();
        drawId.current = requestAnimationFrame(drawCanvas);
        asrWsClient.connect();
        audioRecoder.start();

        return () => {
            audioRecoder.stop();
            asrWsClient.disconnect();
            !!drawId.current && cancelAnimationFrame(drawId.current);
        }
    }, [])

    return (
        <div className='flex flex-col h-10 w-1/2 md:w-1/3 items-center relative'>
            {chatting && (
                <div className="absolute inset-0 z-20 flex items-center justify-center">
                     <button
                        onClick={abort}
                        className="flex items-center gap-2 px-4 py-1.5 bg-red-500 hover:bg-red-600 hover:scale-105 text-white rounded-full transition-all shadow-md"
                    >
                        <Square className="fill-current" size={14} />
                        <span className="text-sm font-medium">Interrupt</span>
                    </button>
                </div>
            )}
            {engineLoading && <div className='flex flex-row gap-1 items-center'>
                    <p className='text-xl font-bold'>Loading Engine...</p>
                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-gray-900"></div>
                </div>
            }
            <canvas id="voice-input" className={clsx('h-full w-full', chatting && 'opacity-20')} />
        </div>
        
    )
});