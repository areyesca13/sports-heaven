import axios from 'axios';
import {useEffect, useState} from "react";

function App(){
    const [data, setData] = useState(null);

    useEffect(() => {
        axios.get("http://127.0.0.1:8000/").then(res=> setData(res.data));},[]);

    return(
        <div>
            <h1>NFL DASHBOARD</h1>
            <pre>{JSON.stringify(data)}</pre>
        </div>
    );
}

export default App;