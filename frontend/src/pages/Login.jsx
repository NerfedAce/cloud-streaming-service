import Input from "../components/Input";
import "./Login.css";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../Api.jsx";

function Login() {

    const [form, setForm] = useState({
        user: "",
        password: ""
    });

    const navigate = useNavigate();

    const handleChange = (field, value) => {
        setForm({
            ...form,
            [field]: value
        });
    };

    const onLogin = async () => {

        try {

            const response = await api.post(
                "/login",
                form
            );

            localStorage.setItem(
                "token",
                response.data.access_token
            );

            navigate(`/dashboard`);

        } catch (err) {

            alert("Incorrect username or password");

        }

    };

    return (

        <div className="login-page">

            <div className="login">

                <h2 className="heading">
                    LOGIN
                </h2>

                <Input
                    value={form.user}
                    onChange={(v)=>handleChange("user",v)}
                    placeholder="Username"
                />

                <Input
                    value={form.password}
                    onChange={(v)=>handleChange("password",v)}
                    placeholder="Password"
                />

                <button onClick={onLogin}>
                    Login
                </button>

            </div>

        </div>

    );

}

export default Login;