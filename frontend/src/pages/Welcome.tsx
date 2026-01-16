import { useState } from 'react';
import { TextInput, Button } from '@mantine/core';
import { useNavigate } from 'react-router-dom';
import { api } from '../api';

export function Welcome() {
    const [shopName, setShopName] = useState('');
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const handleStart = () => {
        // No session creation needed for stateless
        navigate('/import');
    };

    return (
        <div className="min-h-screen bg-gray-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
            <div className="sm:mx-auto sm:w-full sm:max-w-md">
                <h2 className="mt-6 text-center text-3xl font-extrabold text-gray-900">
                    Báo cáo Shopee
                </h2>
                <p className="mt-2 text-center text-sm text-gray-600">
                    Nhập tên Shop để bắt đầu phiên làm việc mới
                </p>
            </div>

            <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
                <div className="bg-white py-8 px-4 shadow sm:rounded-lg sm:px-10 border border-gray-200">
                    <div className="space-y-6">
                        <div>
                            <TextInput
                                label="Tên Shop"
                                placeholder="Ví dụ: Cửa hàng Thời trang A"
                                required
                                value={shopName}
                                onChange={(e) => setShopName(e.currentTarget.value)}
                                radius="md"
                                size="md"
                                labelProps={{ className: 'mb-1 font-medium text-gray-700' }}
                            />
                        </div>

                        <div>
                            <Button
                                fullWidth
                                onClick={handleStart}
                                loading={loading}
                                size="md"
                                color="blue"
                                radius="md"
                            >
                                Bắt đầu phân tích
                            </Button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}
