import { Routes, Route, Navigate } from "react-router-dom";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Upload from "./pages/Upload";
import Stream from "./pages/Stream";

import ProtectedRoute from "./components/ProtectedRoute";

import "./App.css";

function App() {

    return (

        <div className="app">

            <Routes>

                <Route
                    path="/"
                    element={<Navigate to="/login" replace />}
                />

                <Route
                    path="/login"
                    element={<Login />}
                />

                <Route
                    path="/dashboard"
                    element={
                        <ProtectedRoute>
                            <Dashboard />
                        </ProtectedRoute>
                    }
                />

                <Route
                    path="/upload"
                    element={
                        <ProtectedRoute>
                            <Upload />
                        </ProtectedRoute>
                    }
                />

                <Route
                    path="/stream/:id"
                    element={
                        <ProtectedRoute>
                            <Stream />
                        </ProtectedRoute>
                    }
                />

                <Route
                    path="*"
                    element={<h1>404</h1>}
                />

            </Routes>

        </div>

    );

}

export default App;