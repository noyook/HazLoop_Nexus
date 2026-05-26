const BASE_URL = 'https://api.yt-transport.com/api';

const request = (url, options = {}) => {
  return new Promise((resolve, reject) => {
    const token = wx.getStorageSync('token');
    const header = { 'Content-Type': 'application/json' };
    if (token) {
      header['Authorization'] = `Bearer ${token}`;
    }
    wx.request({
      url: BASE_URL + url,
      method: options.method || 'GET',
      data: options.data,
      header,
      timeout: 15000,
      success: (res) => {
        if (res.statusCode === 401) {
          wx.removeStorageSync('token');
          wx.reLaunch({ url: '/pages/index/index' });
          reject(new Error('未登录'));
          return;
        }
        resolve(res.data);
      },
      fail: reject,
    });
  });
};

module.exports = { request, BASE_URL };
