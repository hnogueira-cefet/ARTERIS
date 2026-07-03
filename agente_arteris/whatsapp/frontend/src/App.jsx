import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Conversations from './pages/Conversations.jsx';
import Settings from './pages/Settings.jsx';
import PromptTester from './pages/PromptTester.jsx';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/conversas" element={<Conversations />} />
        <Route path="/conversas/:contactId" element={<Conversations />} />
        <Route path="/configuracoes" element={<Settings />} />
        <Route path="/testador" element={<PromptTester />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Route>
    </Routes>
  );
}
