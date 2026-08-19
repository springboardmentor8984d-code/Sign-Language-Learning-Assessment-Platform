import axios from "axios";

const API_URL = "http://127.0.0.1:8000/profile";

function getToken() {
    return localStorage.getItem("token");
}

function getHeaders() {
    return {
        Authorization: `Bearer ${getToken()}`
    };
}

export async function getProfile() {

    const response = await axios.get(
        `${API_URL}/me`,
        {
            headers: getHeaders()
        }
    );

    return response.data;

}

export async function createProfile(profile) {

    const response = await axios.post(
        API_URL,
        profile,
        {
            headers: getHeaders()
        }
    );

    return response.data;

}

export async function updateProfile(profile) {

    const response = await axios.put(
        `${API_URL}/me`,
        profile,
        {
            headers: getHeaders()
        }
    );

    return response.data;

}