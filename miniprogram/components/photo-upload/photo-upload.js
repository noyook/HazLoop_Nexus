const { request } = require('../../utils/request');

Component({
  data: {
    uploading: false,
  },
  methods: {
    async takePhoto() {
      const that = this;
      wx.chooseMedia({
        count: 1,
        mediaType: ['image'],
        sourceType: ['camera', 'album'],
        success: async (res) => {
          const tempPath = res.tempFiles[0].tempFilePath;
          wx.compressImage({
            src: tempPath,
            quality: 80,
            success: async (compressRes) => {
              that.setData({ uploading: true });
              try {
                const stsRes = await request('/oss/sts-token', { method: 'POST' });
                if (stsRes.code !== 0) {
                  wx.showToast({ title: '获取上传凭证失败', icon: 'none' });
                  that.setData({ uploading: false });
                  return;
                }
                const cred = stsRes.data;
                const ossKey = `photos/${Date.now()}_${Math.random().toString(36).slice(2)}.jpg`;
                await that.uploadToOSS(compressRes.tempFilePath, ossKey, cred);
                that.setData({ uploading: false });
                wx.showToast({ title: '上传成功', icon: 'success' });
                that.triggerEvent('uploaded', { ossKey, tempPath: compressRes.tempFilePath });
              } catch (err) {
                that.setData({ uploading: false });
                wx.showToast({ title: '上传失败', icon: 'none' });
              }
            },
          });
        },
      });
    },
    uploadToOSS(filePath, ossKey, cred) {
      return new Promise((resolve, reject) => {
        wx.uploadFile({
          url: `https://yt-transport-files.oss-cn-hangzhou.aliyuncs.com/${ossKey}`,
          filePath,
          name: 'file',
          formData: {
            key: ossKey,
            OSSAccessKeyId: cred.AccessKeyId,
            'x-oss-security-token': cred.SecurityToken,
            success_action_status: '200',
          },
          success: (res) => {
            if (res.statusCode === 204 || res.statusCode === 200) {
              resolve(ossKey);
            } else {
              reject(new Error('OSS上传失败'));
            }
          },
          fail: reject,
        });
      });
    },
  },
});
