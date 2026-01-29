import * as XLSX from 'xlsx';
import { env } from "~/env";

const BASE_URL = env.NEXT_PUBLIC_API_URL;

const getHeaders = () => {
  const token = localStorage.getItem("token");
  return {
    "Authorization": `Bearer ${token}`,
    "Content-Type": "application/json",
  };
};

const handleResponse = async (response: Response) => {
  if (response.status === 401) {
    localStorage.removeItem("token");
    window.location.href = "/login";
    throw new Error("Session expired. Please login again.");
  }
  if (!response.ok) throw new Error(await response.text());
  return response.json();
};

// Helper to decode text with fallback for GBK (common in Chinese environments)
const decodeText = async (buffer: ArrayBuffer) => {
    const decoderUtf8 = new TextDecoder('utf-8');
    const contentUtf8 = decoderUtf8.decode(buffer);

    // Check for replacement characters (\uFFFD) which indicate encoding errors
    if (contentUtf8.includes('\uFFFD')) {
        try {
            const decoderGbk = new TextDecoder('gbk');
            const contentGbk = decoderGbk.decode(buffer);
            
            const countUtf8 = (contentUtf8.match(/\uFFFD/g) || []).length;
            const countGbk = (contentGbk.match(/\uFFFD/g) || []).length;
            
            if (countGbk < countUtf8) {
                return contentGbk;
            }
        } catch (e) {}
    }
    return contentUtf8;
};

export const getFileContent = async (path: string) => {
  try {
    let buffer: ArrayBuffer;
    let contentType: string | null = null;
    let extension = path.split('.').pop()?.toLowerCase().split('?')[0];

    if (path.startsWith('data:')) {
        const parts = path.split(',');
        const meta = parts[0];
        contentType = meta.split(':')[1].split(';')[0];
        const base64 = parts[1];
        const binaryString = atob(base64);
        buffer = new ArrayBuffer(binaryString.length);
        const bytes = new Uint8Array(buffer);
        for (let i = 0; i < binaryString.length; i++) {
            bytes[i] = binaryString.charCodeAt(i);
        }
        // For data URLs, extension might not be in the path, try to infer from mime
        if (contentType.includes('spreadsheet') || contentType.includes('excel') || contentType.includes('vab.ms-excel')) {
            extension = 'xlsx';
        } else if (contentType.includes('csv')) {
            extension = 'csv';
        }
    } else {
        const response = await fetch(path);
        if (!response.ok) throw new Error(`Failed to load file: ${response.statusText}`);
        contentType = response.headers.get("content-type");
        buffer = await response.arrayBuffer();
    }
    
    // Handle Excel
    if (extension === 'xlsx' || extension === 'xls' || contentType?.includes('spreadsheet') || contentType?.includes('excel')) {
        const workbook = XLSX.read(buffer, { type: 'array' });
        const firstSheetName = workbook.SheetNames[0];
        const worksheet = workbook.Sheets[firstSheetName];
        const jsonData = XLSX.utils.sheet_to_json(worksheet, { header: 1 }) as any[][];
        
        if (jsonData.length === 0) return { type: 'text', content: "Empty Excel file" };
        
        const columns = jsonData[0].map(c => String(c ?? ''));
        const data = jsonData.slice(1);
        
        return {
            type: 'table',
            content: { columns, data }
        };
    }

    // Handle CSV
    if (extension === 'csv' || contentType?.includes('text/csv')) {
        const text = await decodeText(buffer);
        const lines = text.split(/\r?\n/).filter(line => line.trim() !== '');
        if (lines.length === 0) return { type: 'text', content: text };

        const firstLine = lines[0];
        const delimiter = firstLine.includes('\t') ? '\t' : ',';
        
        const parseLine = (line: string) => {
            const result = [];
            let current = '';
            let inQuote = false;
            
            for (let i = 0; i < line.length; i++) {
                const char = line[i];
                if (char === '"') {
                    inQuote = !inQuote;
                } else if (char === delimiter && !inQuote) {
                    result.push(current.trim().replace(/^"|"$/g, '').replace(/""/g, '"'));
                    current = '';
                } else {
                    current += char;
                }
            }
            result.push(current.trim().replace(/^"|"$/g, '').replace(/""/g, '"'));
            return result;
        };

        const columns = parseLine(lines[0]);
        const data = lines.slice(1).map(parseLine);
        
        return {
            type: 'table',
            content: { columns, data }
        };
    }

    // Handle JSON
    if (extension === 'json' || contentType?.includes('application/json')) {
        const text = await decodeText(buffer);
        try {
            const json = JSON.parse(text);
            return { type: 'text', content: JSON.stringify(json, null, 2) };
        } catch (e) {
            return { type: 'text', content: text };
        }
    }
    
    // Default to Text
    const text = await decodeText(buffer);
    return { type: 'text', content: text };

  } catch (e: any) {
    console.error("File preview error:", e);
    throw new Error(e.message || "Failed to load content");
  }
};