'use client'

import { useState, useRef, useEffect } from "react";
import { Github, Menu, Settings as SettingsIcon, Image as ImageIcon, GraduationCap, ChevronDown } from "lucide-react";
import { SENTIO_GITHUB_URL, SENTIO_GUIDE_URL } from '~/lib/constants';
import { Settings } from "./settings"; // Fixed import path
import { Gallery } from "./gallery";

export function Items() {
    const [isOpen, setIsOpen] = useState(false);
    const [isSettingsOpen, setIsSettingsOpen] = useState(false);
    const [isGalleryOpen, setIsGalleryOpen] = useState(false);
    const dropdownRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
                setIsOpen(false);
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    return (
        <div className="relative" ref={dropdownRef}>
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="flex items-center justify-center w-10 h-10 rounded-full hover:bg-black/5 transition-colors"
            >
                {isOpen ? <ChevronDown className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
            </button>

            {isOpen && (
                <div className="absolute right-0 mt-2 w-48 bg-white/90 backdrop-blur-md rounded-xl shadow-lg ring-1 ring-black/5 py-1 z-50">
                    <button
                        onClick={() => {
                            setIsOpen(false);
                            setIsSettingsOpen(true);
                        }}
                        className="flex w-full items-center px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                    >
                        <SettingsIcon className="mr-3 h-4 w-4" />
                        Settings
                    </button>

                    <button
                        onClick={() => {
                            setIsOpen(false);
                            setIsGalleryOpen(true);
                        }}
                        className="flex w-full items-center px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                    >
                        <ImageIcon className="mr-3 h-4 w-4" />
                        Gallery
                    </button>

                    <button
                        onClick={() => {
                            setIsOpen(false);
                            window.open(SENTIO_GUIDE_URL, '_blank');
                        }}
                        className="flex w-full items-center px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                    >
                        <GraduationCap className="mr-3 h-4 w-4" />
                        Guide
                    </button>

                    <button
                        onClick={() => {
                            setIsOpen(false);
                            window.open(SENTIO_GITHUB_URL, '_blank');
                        }}
                        className="flex w-full items-center px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                    >
                        <Github className="mr-3 h-4 w-4" />
                        Open Source
                    </button>
                </div>
            )}
            
            <Settings isOpen={isSettingsOpen} onClose={() => setIsSettingsOpen(false)}/>
            <Gallery isOpen={isGalleryOpen} onClose={() => setIsGalleryOpen(false)}/>
        </div>
    )
}