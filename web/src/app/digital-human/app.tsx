'use client'

import { useEffect, useState } from "react";
import Script from "next/script";
import { Live2d } from './components/live2d';
import ChatBot from './components/chatbot';
import { Header } from './components/header';
import { useAppConfig } from "./hooks/appConfig";


export default function App() {
    const { setAppConfig } = useAppConfig();
    const [ isLoading, setIsLoading ] = useState(true);
    
    // 初始化应用
    useEffect(() => {
        const timer = setTimeout(() => {
            setAppConfig(null);
            setIsLoading(false);
        }, 500); // Give some time for store hydration
        return () => clearTimeout(timer);
    }, [])

    return (
        <div className='w-full h-full relative'>
            <Script src="/live2dcubismcore.min.js" strategy="beforeInteractive" />
            {
                isLoading ?
                <div className="w-screen h-screen z-10 flex items-center justify-center bg-white/80">
                   <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-gray-900"></div>
                </div>
                :
                <div className='flex flex-col w-full h-full relative z-10 pointer-events-none'>
                    {/* Header and ChatBot need pointer-events-auto to be interactable over the Live2D canvas */}
                    <div className="pointer-events-auto">
                        <Header />
                    </div>
                    <div className="flex-1 pointer-events-auto">
                        <ChatBot />
                    </div>
                </div>
            }
            <Live2d />
        </div>
    );
}