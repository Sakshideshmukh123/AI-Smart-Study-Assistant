import { useCallback, useEffect, useRef, useState } from "react";

/** Load data when a component appears. Returns data, error, loading and reload. */
export function useLoad(load) {
  const [state, setState] = useState({ loading: true });
  const latest = useRef(0);
  const reload = useCallback(async () => {
    const call = ++latest.current;
    const finish = (next) => call === latest.current && setState(next);
    setState((old) => ({ ...old, loading: true, error: undefined }));
    try {
      finish({ data: await load(), loading: false });
    } catch (error) {
      finish({ error, loading: false });
    }
  }, [load]);
  useEffect(() => {
    reload();
    return () => { latest.current += 1; };
  }, [reload]);
  return { ...state, reload };
}

/** Run an action on demand, such as submitting a form. */
export function useAction(action) {
  const [state, setState] = useState({ loading: false });
  const run = async (...args) => {
    setState({ loading: true });
    try {
      const data = await action(...args);
      setState({ data, loading: false });
      return data;
    } catch (error) {
      setState({ error, loading: false });
    }
  };
  return { ...state, run };
}

/** Like useLoad, for a request that depends on filters. Searches wait until typing stops. */
export function useSearch(load, filters, delay = 250) {
  const key = JSON.stringify(filters);
  const [settled, setSettled] = useState(key);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(key), delay);
    return () => clearTimeout(timer);
  }, [key, delay]);
  const call = useCallback(() => load(JSON.parse(settled)), [load, settled]);
  return useLoad(call);
}
