import Card from "../components/Card";
import api from "../Api.jsx";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import "./Dashboard.css";

function Dashboard() {
    const [videos, setVideos] = useState([]);
    const navigate = useNavigate();

    useEffect(() => {
        const fetchVideos = async () => {
            try {
                const response = await api.get(
                    "/api/videos"
                );

                console.log("RESPONSE:", response);
                console.log("DATA:", response.data);
                console.log("IS ARRAY:", Array.isArray(response.data));

                setVideos(response.data);

            } catch (err) {
                console.log(err);

                if (err.response?.status === 401) {
                    localStorage.removeItem("token");
                    navigate("/login");
                }
            }
        };

        fetchVideos();
    }, [navigate]);

    return (
        <div className="dashboard">

            <div className="changeTab">
                <h2
                    className="upload-tab"
                    onClick={() => navigate("/upload")}
                >
                    Upload
                </h2>
            </div>

            {videos.map((video) => (
                <Card
                    key={video.id}
                    id={video.id}
                    img={video.img}
                    title={video.title}
                    length={video.length}
                />
            ))}

        </div>
    );
}

export default Dashboard;
