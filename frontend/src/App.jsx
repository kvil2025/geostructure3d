import { useState, useCallback } from 'react';
import Header from './components/Header';
import UploadZone from './components/UploadZone';
import PointCloudViewer from './components/PointCloudViewer';
import Sidebar from './components/Sidebar';
import AnalysisPanel from './components/AnalysisPanel';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8080';

function App() {
  const [session, setSession] = useState(null);
  const [results, setResults] = useState(null);
  const [pointcloud, setPointcloud] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [processingLog, setProcessingLog] = useState([]);
  const [selectedPlane, setSelectedPlane] = useState(null);
  const [colorMode, setColorMode] = useState('sets'); // 'rgb' | 'elevation' | 'sets' | 'planes'

  const handleUpload = useCallback(async (file) => {
    const formData = new FormData();
    formData.append('file', file);

    try {
      // Upload
      const uploadRes = await fetch(`${API_URL}/api/upload`, {
        method: 'POST',
        body: formData,
      });
      if (!uploadRes.ok) throw new Error('Upload failed');
      const uploadData = await uploadRes.json();
      setSession(uploadData);

      // Process
      setProcessing(true);
      setProcessingLog(['Uploading complete, starting analysis...']);

      const processRes = await fetch(`${API_URL}/api/process/${uploadData.session_id}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      if (!processRes.ok) throw new Error('Processing failed');
      const processData = await processRes.json();
      setProcessingLog(processData.log || []);

      // Get full results
      const resultsRes = await fetch(`${API_URL}/api/results/${uploadData.session_id}`);
      const resultsData = await resultsRes.json();
      setResults(resultsData);

      // Get point cloud data
      const pcRes = await fetch(`${API_URL}/api/pointcloud/${uploadData.session_id}`);
      const pcData = await pcRes.json();
      setPointcloud(pcData);

      setProcessing(false);
    } catch (err) {
      console.error('Error:', err);
      setProcessing(false);
      setProcessingLog(prev => [...prev, `Error: ${err.message}`]);
    }
  }, []);

  const handleGenerateSynthetic = useCallback(async () => {
    try {
      setProcessing(true);
      setProcessingLog(['Generating synthetic outcrop...']);

      // Generate synthetic data
      const genRes = await fetch(`${API_URL}/api/generate-synthetic`, { method: 'POST' });
      if (!genRes.ok) throw new Error('Generation failed');
      const genData = await genRes.json();
      setSession({ session_id: genData.session_id, filename: 'synthetic_outcrop.ply' });
      setProcessingLog(prev => [...prev, genData.message]);

      // Process it
      setProcessingLog(prev => [...prev, 'Processing point cloud...']);
      const processRes = await fetch(`${API_URL}/api/process/${genData.session_id}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      if (!processRes.ok) throw new Error('Processing failed');
      const processData = await processRes.json();
      setProcessingLog(processData.log || []);

      // Get results
      const resultsRes = await fetch(`${API_URL}/api/results/${genData.session_id}`);
      const resultsData = await resultsRes.json();
      setResults(resultsData);

      // Get point cloud
      const pcRes = await fetch(`${API_URL}/api/pointcloud/${genData.session_id}`);
      const pcData = await pcRes.json();
      setPointcloud(pcData);

      setProcessing(false);
    } catch (err) {
      console.error('Error:', err);
      setProcessing(false);
      setProcessingLog(prev => [...prev, `Error: ${err.message}`]);
    }
  }, []);

  const handleRMRUpdate = useCallback(async (params) => {
    if (!session) return;
    try {
      const res = await fetch(`${API_URL}/api/rmr/${session.session_id}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      });
      const data = await res.json();
      setResults(prev => ({
        ...prev,
        rmr: { ...prev.rmr, default_result: data.rmr },
        q_system: { ...prev.q_system, default_result: data.q_system },
      }));
    } catch (err) {
      console.error('RMR update failed:', err);
    }
  }, [session]);

  const hasResults = results && pointcloud;

  return (
    <div className={`app-shell ${hasResults ? '' : 'no-analysis'}`}>
      <Header
        session={session}
        results={results}
        onReset={() => {
          setSession(null);
          setResults(null);
          setPointcloud(null);
          setProcessingLog([]);
          setSelectedPlane(null);
        }}
      />

      {hasResults && (
        <Sidebar
          results={results}
          selectedPlane={selectedPlane}
          onSelectPlane={setSelectedPlane}
          colorMode={colorMode}
          onColorModeChange={setColorMode}
        />
      )}

      <div className="app-main">
        {!session && !processing && (
          <UploadZone
            onUpload={handleUpload}
            onGenerateSynthetic={handleGenerateSynthetic}
          />
        )}

        {processing && (
          <div className="processing-overlay">
            <div className="processing-spinner" />
            <h3 style={{ marginBottom: 16 }}>Analyzing geological structures...</h3>
            <div className="processing-log">
              {processingLog.map((msg, i) => (
                <div key={i} className="log-entry" style={{ animationDelay: `${i * 0.1}s` }}>
                  {msg}
                </div>
              ))}
            </div>
          </div>
        )}

        {hasResults && (
          <PointCloudViewer
            pointcloud={pointcloud}
            planes={results.planes}
            sets={results.sets}
            selectedPlane={selectedPlane}
            colorMode={colorMode}
          />
        )}
      </div>

      {hasResults && (
        <AnalysisPanel
          results={results}
          selectedPlane={selectedPlane}
          onSelectPlane={setSelectedPlane}
          onRMRUpdate={handleRMRUpdate}
        />
      )}
    </div>
  );
}

export default App;
