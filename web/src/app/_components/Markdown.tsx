import ReactMarkdown, { type Options } from "react-markdown";
import remarkGfm from "remark-gfm";

import { cn, getFullAssetUrl } from "~/core/utils";

export function Markdown({
  className,
  children,
  style,
  onImageClick,
  onFileClick,
  ...props
}: Options & { 
  className?: string; 
  style?: React.CSSProperties;
  onImageClick?: (url: string) => void;
  onFileClick?: (url: string, name: string) => void;
}) {
  return (
    <div className={cn(className, "markdown")} style={style}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: ({ href, children }) => {
            const isAsset = href?.includes("/assets/") || href?.startsWith("assets/");
            if (isAsset && onFileClick && href) {
                const fullUrl = getFullAssetUrl(href);
                // Extract filename from URL or use children text if it looks like a filename
                let name = "File";
                if (typeof children === 'string') name = children;
                else if (Array.isArray(children) && typeof children[0] === 'string') name = children[0];
                else name = href.split('/').pop() || "File";
                
                return (
                    <span 
                        onClick={() => onFileClick(fullUrl, name)} 
                        className="cursor-pointer text-primary hover:underline"
                        title="Preview File"
                    >
                        {children}
                    </span>
                );
            }
            return (
                <a href={href} target="_blank" rel="noopener noreferrer">
                  {children}
                </a>
            );
          },
          img: ({ src, alt, ...props }) => {
             const fullUrl = getFullAssetUrl(src);
             return (
               <img 
                 src={fullUrl} 
                 alt={alt} 
                 onClick={() => onImageClick?.(fullUrl)}
                 className={cn(onImageClick && "cursor-zoom-in hover:opacity-90 transition-opacity")}
                 {...props} 
               />
             );
          }
        }}
        {...props}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}