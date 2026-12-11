import { useState, useEffect } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { 
  MessageSquarePlus, 
  MessageSquare, 
  LayoutDashboard, 
  Activity,
  BarChart2,
  Network, 
  Settings, 
  Menu,
  ChevronLeft,
  MoreVertical,
  Pencil,
  Trash2,
  X
} from "lucide-react";
import { storage, Conversation } from "../utils/storage";

export function Sidebar() {
  const [expanded, setExpanded] = useState(true);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [showMenu, setShowMenu] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const location = useLocation();
  const navigate = useNavigate();

  const navItems = [
    { icon: <MessageSquare size={18} />, label: "Chat", path: "/" },
    { icon: <LayoutDashboard size={18} />, label: "Dashboard", path: "/dashboard" },
    { icon: <Activity size={18} />, label: "Flight Recorder", path: "/flight-recorder" },
    { icon: <BarChart2 size={18} />, label: "Performance", path: "/performance" },
    { icon: <Network size={18} />, label: "Architecture", path: "/architecture" },
  ];

  // Load conversations from localStorage and listen for updates
  useEffect(() => {
    const loadConversations = () => {
      setConversations(storage.getConversations());
    };
    
    loadConversations();
    
    // Listen for storage changes from other tabs
    const handleStorageChange = () => loadConversations();
    window.addEventListener('storage', handleStorageChange);
    
    // Check for updates every 2 seconds (less frequent to reduce redundancy)
    const interval = setInterval(loadConversations, 2000);
    
    return () => {
      window.removeEventListener('storage', handleStorageChange);
      clearInterval(interval);
    };
  }, []);

  // Group conversations by date
  const groupedConversations = () => {
    const now = Date.now();
    const today = now - (now % 86400000);
    const yesterday = today - 86400000;
    
    const groups: { [key: string]: Conversation[] } = {
      Today: [],
      Yesterday: [],
      Earlier: []
    };

    conversations.forEach(conv => {
      if (conv.updatedAt >= today) {
        groups.Today.push(conv);
      } else if (conv.updatedAt >= yesterday) {
        groups.Yesterday.push(conv);
      } else {
        groups.Earlier.push(conv);
      }
    });

    return groups;
  };

  const handleNewChat = () => {
    storage.clearCurrentConversationId();
    navigate("/");
  };

  const handleDelete = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    storage.deleteConversation(id);
    setConversations(storage.getConversations());
    setShowMenu(null);
  };

  const handleRename = (e: React.MouseEvent, id: string, currentTitle: string) => {
    e.stopPropagation();
    setEditingId(id);
    setEditTitle(currentTitle);
    setShowMenu(null);
  };

  const handleSaveRename = (id: string) => {
    if (editTitle.trim()) {
      storage.renameConversation(id, editTitle.trim());
      setConversations(storage.getConversations());
    }
    setEditingId(null);
    setEditTitle("");
  };

  const handleLoadConversation = (id: string) => {
    storage.setCurrentConversationId(id);
    navigate(`/chat/${id}`);
  };

  const groups = groupedConversations();

  return (
    <aside 
      className={`relative flex flex-col h-full bg-[#0a0b10] border-r border-infera-border transition-all duration-300 ease-in-out ${expanded ? 'w-[260px]' : 'w-[70px]'}`}
    >
      {/* Header / Logo */}
      <div className="h-14 flex items-center px-4 border-b border-infera-border shrink-0">
        <button 
          onClick={() => setExpanded(!expanded)} 
          className="text-infera-textSecondary hover:text-infera-textPrimary transition-colors mr-3 focus:outline-none"
        >
          {expanded ? <ChevronLeft size={20} /> : <Menu size={20} />}
        </button>
        
        {expanded && (
          <div className="flex items-center gap-2 overflow-hidden fade-in">
            <div className="w-6 h-6 flex items-center justify-center bg-gradient-to-tr from-infera-accent1 to-infera-accent3 rounded text-white font-bold text-xs shrink-0">
              I
            </div>
            <span className="font-semibold text-[15px] tracking-wide">INFERA AI</span>
          </div>
        )}
      </div>

      <div className="flex-1 overflow-y-auto py-4 flex flex-col gap-1 px-3 custom-scrollbar">
        {/* New Chat Button */}
        <button 
          onClick={handleNewChat}
          className={`flex items-center gap-3 p-2.5 rounded-lg mb-4 transition-colors ${
            expanded ? 'bg-infera-card border border-infera-border hover:bg-infera-cardHover text-infera-textPrimary' 
                     : 'justify-center text-infera-textPrimary hover:bg-infera-card'
          }`}
          title="New Chat"
        >
          <MessageSquarePlus size={18} className="shrink-0 text-infera-accent2" />
          {expanded && <span className="text-[14px] font-medium whitespace-nowrap">New Chat</span>}
        </button>

        {/* Navigation Links */}
        <div className="flex flex-col gap-1 mb-6">
          {expanded && (
            <span className="text-[11px] font-semibold text-infera-textSecondary tracking-wider uppercase mb-2 px-2 mt-2">
              Workspace
            </span>
          )}
          {navItems.map((item) => {
            const isActive = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-3 p-2.5 rounded-lg transition-colors ${
                  isActive 
                    ? 'bg-infera-accent1/10 text-infera-accent2 font-medium' 
                    : 'text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-card'
                } ${!expanded && 'justify-center'}`}
                title={item.label}
              >
                <div className="shrink-0">{item.icon}</div>
                {expanded && <span className="text-[14px] whitespace-nowrap">{item.label}</span>}
              </Link>
            );
          })}
        </div>

        {/* Recent Chats (Only if expanded) */}
        {expanded && (
          <div className="flex flex-col gap-1">
            <span className="text-[11px] font-semibold text-infera-textSecondary tracking-wider uppercase mb-2 px-2">
              Recent Chats
            </span>
            
            {Object.entries(groups).map(([groupName, convs]) => 
              convs.length > 0 && (
                <div key={groupName} className="mb-3">
                  <span className="text-[11px] font-medium text-infera-textSecondary/70 px-2 mb-1 block">
                    {groupName}
                  </span>
                  {convs.map((conv) => (
                    <div
                      key={conv.id}
                      className="relative group"
                      onMouseEnter={() => setShowMenu(conv.id)}
                      onMouseLeave={() => setShowMenu(null)}
                    >
                      {editingId === conv.id ? (
                        <div className="flex items-center gap-2 px-3 py-2 rounded-lg bg-infera-card border border-infera-accent1/50">
                          <input
                            type="text"
                            value={editTitle}
                            onChange={(e) => setEditTitle(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') handleSaveRename(conv.id);
                              if (e.key === 'Escape') {
                                setEditingId(null);
                                setEditTitle("");
                              }
                            }}
                            className="flex-1 bg-transparent text-[13px] text-infera-textPrimary outline-none"
                            autoFocus
                          />
                          <button
                            onClick={() => handleSaveRename(conv.id)}
                            className="p-1 text-infera-accent2 hover:text-infera-accent3"
                          >
                            <X size={14} />
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => handleLoadConversation(conv.id)}
                          className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-[13px] transition-colors ${
                            location.pathname === `/chat/${conv.id}`
                              ? 'bg-infera-accent1/10 text-infera-accent2'
                              : 'text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-card'
                          }`}
                        >
                          <span className="truncate">{conv.title}</span>
                          {showMenu === conv.id && (
                            <div className="flex items-center gap-1">
                              <button
                                onClick={(e) => handleRename(e, conv.id, conv.title)}
                                className="p-1 text-infera-textSecondary hover:text-infera-textPrimary"
                              >
                                <Pencil size={12} />
                              </button>
                              <button
                                onClick={(e) => handleDelete(e, conv.id)}
                                className="p-1 text-infera-textSecondary hover:text-red-400"
                              >
                                <Trash2 size={12} />
                              </button>
                            </div>
                          )}
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )
            )}
            
            {conversations.length === 0 && (
              <div className="text-[13px] text-infera-textSecondary/70 italic px-3 py-2">
                No recent conversations
              </div>
            )}
          </div>
        )}
      </div>

      {/* Bottom Settings */}
      <div className="p-3 border-t border-infera-border shrink-0">
        <Link
          to="/settings"
          className={`flex items-center gap-3 p-2.5 rounded-lg transition-colors text-infera-textSecondary hover:text-infera-textPrimary hover:bg-infera-card ${
            location.pathname === '/settings' ? 'bg-infera-accent1/10 text-infera-accent2' : ''
          } ${!expanded && 'justify-center'}`}
          title="Settings"
        >
          <Settings size={18} className="shrink-0" />
          {expanded && <span className="text-[14px] whitespace-nowrap">Settings</span>}
        </Link>
      </div>
    </aside>
  );
}
