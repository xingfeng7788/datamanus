import React, { useState } from 'react';
import { X } from 'lucide-react';

export const Button = ({ children, onClick, onPress, className = "", variant, color, isIconOnly, ...props }: any) => {
  const baseClasses = "inline-flex items-center justify-center font-medium transition-all focus:outline-none active:scale-95 disabled:opacity-50 disabled:pointer-events-none";
  const sizeClasses = isIconOnly ? "p-2 rounded-full" : "px-4 py-2 rounded-xl";
  const colorClasses = color === 'danger' 
    ? "bg-red-50 text-red-600 hover:bg-red-100" 
    : variant === 'light' 
      ? "bg-transparent text-gray-600 hover:bg-gray-100" 
      : "bg-blue-600 text-white hover:bg-blue-700 shadow-md shadow-blue-500/20";
  
  return (
    <button 
      onClick={onClick || onPress} 
      className={`${baseClasses} ${sizeClasses} ${colorClasses} ${className}`} 
      {...props}
    >
      {children}
    </button>
  );
};

export const Modal = ({ isOpen, onClose, children, size, ...props }: any) => {
  if (!isOpen) return null;
  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/40 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className={`bg-white/90 backdrop-blur-xl border border-white/20 rounded-3xl shadow-2xl w-full max-h-[90vh] overflow-hidden flex flex-col animate-in zoom-in-95 duration-200 ${size === '5xl' ? 'max-w-5xl' : 'max-w-3xl'}`}>
        {children}
      </div>
    </div>
  );
};

export const ModalContent = ({ children }: any) => <div className="flex flex-col h-full">{children}</div>;
export const ModalHeader = ({ children, className = "" }: any) => (
  <div className={`p-6 border-b border-gray-100 font-bold text-xl flex justify-between items-center text-gray-800 ${className}`}>
    {children}
  </div>
);
export const ModalBody = ({ children, className = "" }: any) => <div className={`p-6 overflow-y-auto custom-scrollbar ${className}`}>{children}</div>;
export const ModalFooter = ({ children }: any) => <div className="p-6 border-t border-gray-100 flex justify-end gap-3 bg-gray-50/50">{children}</div>;

export const useDisclosure = ({ isOpen, onClose }: any) => ({ isOpen, onOpen: () => {}, onOpenChange: onClose });
export const useDraggable = ({ targetRef }: any) => ({ moveProps: {} });

export const Tabs = ({ children, ...props }: any) => {
    const [activeTab, setActiveTab] = useState(children[0]?.key);
    return (
        <div className="flex flex-col h-full">
            <div className="flex gap-2 p-1 bg-gray-100 rounded-xl mb-6 self-start">
                {children.map((child: any) => (
                    <button
                        key={child.key}
                        onClick={() => setActiveTab(child.key)}
                        className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-all ${activeTab === child.key ? 'bg-white text-blue-600 shadow-sm' : 'text-gray-500 hover:text-gray-700'}`}
                    >
                        {child.props.title}
                    </button>
                ))}
            </div>
            <div className="flex-1 overflow-auto animate-in slide-in-from-bottom-2 duration-300">
                {children.map((child: any) => {
                    if (child.key !== activeTab) return null;
                    return <div key={child.key} className="h-full">{child.props.children}</div>;
                })}
            </div>
        </div>
    );
};
export const Tab = ({ children }: any) => <>{children}</>;

export const Card = ({ children, className = "", isPressable, onPress, shadow, ...props }: any) => (
    <div 
        onClick={isPressable ? onPress : undefined}
        className={`bg-white/70 backdrop-blur-md rounded-2xl border border-white/20 shadow-sm overflow-hidden ${isPressable ? 'cursor-pointer hover:shadow-md hover:-translate-y-0.5 transition-all duration-200' : ''} ${className}`}
        {...props}
    >
        {children}
    </div>
);
export const CardBody = ({ children, className = "" }: any) => <div className={`p-4 ${className}`}>{children}</div>;
export const CardFooter = ({ children, className = "" }: any) => <div className={`p-4 border-t border-gray-50 bg-gray-50/30 flex items-center ${className}`}>{children}</div>;

export const Divider = () => <hr className="my-4 border-gray-100" />;

export const Switch = ({ children, isSelected, defaultSelected, onValueChange, color }: any) => {
    const [checked, setChecked] = useState(defaultSelected || isSelected || false);
    const handleChange = (e: any) => {
        const val = e.target.checked;
        setChecked(val);
        if (onValueChange) onValueChange(val);
    };
    return (
        <label className="flex items-center cursor-pointer gap-3 group">
            <div className="relative">
                <input type="checkbox" className="sr-only" checked={checked} onChange={handleChange} />
                <div className={`block w-11 h-6 rounded-full transition-colors ${checked ? 'bg-blue-600' : 'bg-gray-200'}`}></div>
                <div className={`dot absolute left-1 top-1 bg-white w-4 h-4 rounded-full transition-transform duration-200 ${checked ? 'translate-x-5' : ''}`}></div>
            </div>
            <span className="text-gray-700 font-medium group-hover:text-gray-900 transition-colors">{children}</span>
        </label>
    );
};

export const Select = ({ children, label, onSelectionChange, defaultSelectedKeys, className = "" }: any) => (
    <div className={`flex flex-col gap-1.5 ${className}`}>
        {label && <span className="text-xs font-bold text-gray-400 uppercase tracking-wider ml-1">{label}</span>}
        <select 
            className="border border-gray-200 rounded-xl p-2.5 bg-white shadow-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 outline-none transition-all appearance-none cursor-pointer"
            onChange={(e) => onSelectionChange({ currentKey: e.target.value })}
            defaultValue={defaultSelectedKeys?.[0]}
        >
            {children}
        </select>
    </div>
);
export const SelectItem = ({ children, ...props }: any) => <option value={props.key || children}>{children}</option>;

export const Image = ({ src, alt, className = "", isZoomed, shadow, radius, ...props }: any) => <img src={src} alt={alt} className={`rounded-xl ${className}`} {...props} />;
export const Link = ({ children, href, ...props }: any) => <a href={href} className="text-blue-600 hover:text-blue-700 font-medium underline-offset-4 hover:underline transition-all" {...props}>{children}</a>;

export const Spinner = ({ size, color, className = "" }: any) => (
    <div className={`animate-spin rounded-full border-2 border-gray-200 border-b-blue-600 ${size === 'lg' ? 'w-8 h-8' : 'w-5 h-5'} ${className}`}></div>
);

export const addToast = ({ title, color }: any) => {
    // console.log(`Toast: ${title} (${color})`);
};

export const Input = ({ label, value, onValueChange, className = "", placeholder, ...props }: any) => (
    <div className={`flex flex-col gap-1.5 ${className}`}>
        {label && <span className="text-xs font-bold text-gray-400 uppercase tracking-wider ml-1">{label}</span>}
        <input 
            type="text" 
            className="border border-gray-200 rounded-xl p-2.5 bg-white shadow-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 outline-none transition-all" 
            value={value} 
            onChange={(e) => onValueChange && onValueChange(e.target.value)} 
            placeholder={placeholder} 
            {...props} 
        />
    </div>
);

export const Slider = ({ label, value, defaultValue, minValue, maxValue, step, onChange, onChangeEnd, className = "" }: any) => {
    const [val, setVal] = useState(value || defaultValue || minValue);
    const handleChange = (e: any) => {
        const v = parseFloat(e.target.value);
        setVal(v);
        if (onChange) onChange(v);
    };
    const handleMouseUp = () => {
        if (onChangeEnd) onChangeEnd(val);
    };
    return (
        <div className={`flex flex-col gap-2 ${className}`}>
            <div className="flex justify-between items-center ml-1">
                {label && <span className="text-xs font-bold text-gray-400 uppercase tracking-wider">{label}</span>}
                <span className="text-sm font-mono text-blue-600 bg-blue-50 px-2 py-0.5 rounded-md">{val}</span>
            </div>
            <input 
                type="range" 
                min={minValue} 
                max={maxValue} 
                step={step} 
                value={val} 
                onChange={handleChange} 
                onMouseUp={handleMouseUp}
                onTouchEnd={handleMouseUp}
                className="w-full h-1.5 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
            />
        </div>
    );
};

export const Skeleton = ({ className = "", children }: any) => <div className={`animate-pulse bg-gray-100 rounded-xl ${className}`}>{children}</div>;

export const Autocomplete = ({ children, label, onSelectionChange, selectedKey, className = "", placeholder }: any) => {
    return (
        <div className={`flex flex-col gap-1.5 ${className}`}>
            {label && <span className="text-xs font-bold text-gray-400 uppercase tracking-wider ml-1">{label}</span>}
            <div className="relative">
                <select 
                    className="w-full border border-gray-200 rounded-xl p-2.5 bg-white shadow-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 outline-none transition-all appearance-none cursor-pointer"
                    onChange={(e) => onSelectionChange({ currentKey: e.target.value })}
                    value={selectedKey}
                >
                    <option value="" disabled>{placeholder || "Select..."}</option>
                    {children}
                </select>
                <div className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-gray-400">
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7"></path></svg>
                </div>
            </div>
        </div>
    );
};

export const AutocompleteItem = ({ children, ...props }: any) => <option value={props.key || children}>{children}</option>;
