import React from 'react';
import { Plus, MessageSquare, Trash2 } from 'lucide-react';

interface SidebarProps {
    conversations: any[];
    currentId: string | null;
    onSelect: (id: string) => void;
    onNew: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ conversations, currentId, onSelect, onNew }) => {
    return (
        <div className="w-64 border-r border-gray-200 dark:border-gray-800 h-full flex flex-col bg-gray-50 dark:bg-gray-950">
            <div className="p-4 border-b border-gray-200 dark:border-gray-800">
                <button
                    onClick={onNew}
                    className="w-full flex items-center justify-center gap-2 bg-black dark:bg-white text-white dark:text-black py-2 px-4 rounded-lg hover:opacity-90 transition-opacity"
                >
                    <Plus size={16} />
                    <span>New Chat</span>
                </button>
            </div>

            <div className="flex-1 overflow-y-auto p-2 space-y-2">
                {conversations.map((conv) => (
                    <div
                        key={conv.id}
                        onClick={() => onSelect(conv.id)}
                        className={`p-3 rounded-lg cursor-pointer flex items-center gap-3 hover:bg-gray-200 dark:hover:bg-gray-800 transition-colors ${currentId === conv.id ? 'bg-gray-200 dark:bg-gray-800' : ''
                            }`}
                    >
                        <MessageSquare size={16} className="text-gray-500" />
                        <div className="truncate text-sm font-medium">
                            {conv.title || "Untitled Chat"}
                        </div>
                    </div>
                ))}

                {conversations.length === 0 && (
                    <div className="text-center text-gray-500 text-xs mt-4">
                        No history yet
                    </div>
                )}
            </div>
        </div>
    );
};
