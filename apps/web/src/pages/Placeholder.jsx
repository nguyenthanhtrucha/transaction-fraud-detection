import React from 'react';
import { InlineAlert } from '../components/index.js';

// Fallback for a route that has no dedicated screen. With the API wired, every
// screen in the navigation resolves to a real view — this only shows for an
// unknown or mistyped route.
export default function Placeholder({ cfg }) {
  return (
    <InlineAlert tone="info" icon="compass" title={cfg.title || 'Màn hình không xác định'}>
      Màn hình này chưa được định tuyến. Dùng thanh điều hướng bên trái để mở một luồng nghiệp vụ.
    </InlineAlert>
  );
}

