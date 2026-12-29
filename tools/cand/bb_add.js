async num => { try {
  const r = await fetch('https://www.bestbuy.com/cart/api/v1/addToCart', {method: 'POST', credentials: 'include', signal: AbortSignal.timeout(12000),
    headers: {'content-type': 'application/json; charset=UTF-8', 'accept': 'application/json'}, body: JSON.stringify({items: [{skuId: String(num)}]})});
  return {status: r.status, text: (await r.text()).slice(0, 20000)}; } catch (e) { return {status: 0, text: String(e)}; } }