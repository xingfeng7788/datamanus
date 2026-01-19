'use client'

import React, { useEffect } from 'react';
import { LAppDelegate } from '~/lib/live2d/src/lappdelegate';
import * as LAppDefine from '~/lib/live2d/src/lappdefine';
import { useSentioBackgroundStore, useSentioChatModeStore } from "~/lib/store/sentio";
import { useLive2D } from '../hooks/live2d';
import { CHAT_MODE } from '~/lib/protocol';
import clsx from 'clsx';

export function Live2d() {
    const { ready } = useLive2D();
    const { background } = useSentioBackgroundStore();
    const { chatMode } = useSentioChatModeStore();

    const handleLoad = () => {
        if (LAppDelegate.getInstance().initialize() == false) {
            return;
        }
        LAppDelegate.getInstance().run();
    }

    const handleResize = () => {
        if (LAppDefine.CanvasSize === 'auto') {
            LAppDelegate.getInstance().onResize();
        }
    }

    const handleBeforeUnload = () => {
        // 释放实例
        LAppDelegate.releaseInstance();
    }

        // useEffect(() => {

        //     // 切换背景图

        //     if (canvasRef.current) {

        //         if (background) {

        //             canvasRef.current.style.backgroundImage = `url('${background.link}')`;

        //         } else {

        //             canvasRef.current.style.backgroundImage = 'none';

        //         }

        //     }

        // }, [background])

    

        useEffect(() => {
            let timeoutId: NodeJS.Timeout;

            const checkScriptLoaded = () => {
                if ((window as any).Live2DCubismCore) {
                    handleLoad();
                    window.addEventListener('resize', handleResize);
                } else {
                    timeoutId = setTimeout(checkScriptLoaded, 100);
                }
            };
            
            checkScriptLoaded();

            return () => {
                clearTimeout(timeoutId);
                window.removeEventListener('resize', handleResize);
                handleBeforeUnload();
            }
        }, []);

    

        return (

            <div className='absolute top-0 left-0 w-full h-full z-0'>

                {

                    background && (background.link.endsWith('.mp4') ? 

                    <video 
                        className='absolute top-0 left-0 w-full h-full object-cover z-[-1]' 
                        autoPlay 
                        muted 
                        loop
                        playsInline
                        preload="auto"
                        src={background.link}
                        style={{ pointerEvents: 'none' }}
                    />

                    :

                    <img 

                        src={background.link}

                        alt="Background Image"

                        className='absolute top-0 left-0 w-full h-full object-cover z-[-1]'

                    />

                    )

                }

                {

                    !ready &&  <div className='absolute top-0 left-0 w-full h-full flex flex-col gap-4 items-center justify-center z-50 bg-white/50 backdrop-blur-sm'>

                        <p className='text-xl font-bold'>Loading Digital Human...</p>

                        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>

                    </div>

                }

                <canvas

                    id="live2dCanvas"

                    className={clsx(
                        'h-full bg-center bg-cover relative z-0 transition-all duration-500 ease-in-out',
                        chatMode === CHAT_MODE.DIALOGUE ? 'w-full lg:w-1/2' : 'w-full'
                    )}

                />

            </div>   

        )

    }

    