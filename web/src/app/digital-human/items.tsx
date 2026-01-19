'use client'

import { useState } from "react";
import { Image as ImageIcon } from "lucide-react";
import { Gallery } from "./gallery";

export function Items() {
    const [isGalleryOpen, setIsGalleryOpen] = useState(false);

    return (
        <div className="relative">
            <button
                onClick={() => setIsGalleryOpen(true)}
                className="flex items-center justify-center w-10 h-10 rounded-full bg-white/60 backdrop-blur-md border border-white/40 shadow-sm hover:bg-white/80 hover:shadow-md transition-all active:scale-95 group"
                title="Gallery"
            >
                <ImageIcon className="w-5 h-5 text-gray-700 group-hover:text-blue-600 transition-colors" />
            </button>

            <Gallery isOpen={isGalleryOpen} onClose={() => setIsGalleryOpen(false)}/>
        </div>
    )
}