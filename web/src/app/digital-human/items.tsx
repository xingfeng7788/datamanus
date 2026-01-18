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
                className="flex items-center justify-center w-10 h-10 rounded-full bg-white/80 border border-gray-200 shadow-sm hover:bg-gray-50 transition-colors"
                title="Gallery"
            >
                <ImageIcon className="w-5 h-5 text-gray-700" />
            </button>

            <Gallery isOpen={isGalleryOpen} onClose={() => setIsGalleryOpen(false)}/>
        </div>
    )
}