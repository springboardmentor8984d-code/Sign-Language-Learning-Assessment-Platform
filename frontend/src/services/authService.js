import axios from "axios";

const API_URL = "http://127.0.0.1:8000/auth";

export async function login(data) {

    const response = await axios.post(
        `${API_URL}/login`,
        data
    );

    return response.data;
}

export async function register(data) {

    const response = await axios.post(
        `${API_URL}/register`,
        data
    );

    return response.data;
}